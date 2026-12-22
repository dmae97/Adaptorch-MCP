# Transports

Moved from the README on 22 December 2026. The text is unchanged apart from this heading.

## stdio MCP

Use stdio for local clients such as Claude Code or desktop MCP hosts.

```bash
export ADAPTORCH_CONTROL_PLANE_TOKEN="<your-token>"
adaptorch-mcp --transport stdio --base-url https://adaptorch.com
```

Without the token, stdio still starts so registries can inspect it: `initialize`,
`ping` and `tools/list` come from a pinned catalog shipped in the package, and every
tool call fails with `-32001` before any network request. Listing tools proves only
that the server starts; it does not run anything. The root `Dockerfile` builds this
stdio server from a pinned commit; Glama uses the build spec in `docs/glama.md`.

### stdio over SSH

To run the wrapper on another machine, let SSH carry stdio. Keep the tokens in that
host's environment, not on the command line, and make sure the remote shell prints
nothing of its own:

```bash
claude mcp add adaptorch -- ssh -T build-host /opt/adaptorch/bin/adaptorch-mcp \
  --transport stdio --base-url https://adaptorch.com
```

- `-T` disables the pseudo-terminal, so no CR/LF translation or echo reaches the
  JSON-RPC stream. A login banner or an `echo` in a remote rc file corrupts it.
- SSH does not forward `ADAPTORCH_CONTROL_PLANE_TOKEN` by default. Set it on the
  remote host, or allow it explicitly with `SendEnv`/`AcceptEnv`.
- Check the path before configuring a client:
  `adaptorch-mcp-smoke --command "ssh -T build-host /opt/adaptorch/bin/adaptorch-mcp"`.
  The smoke reports non-JSON stdout as such and no longer stalls when the SSH
  session keeps stdout open after the answers arrive.
- When the session drops, the server sees EOF on stdin and exits; a run it already
  submitted keeps going on the control plane. Read it again with `resume_run_id`
  or `adaptorchctl run wait`, never by submitting again.

## HTTP MCP

Use HTTP for local gateways, reverse proxies, or remote MCP clients.

```bash
export ADAPTORCH_CONTROL_PLANE_TOKEN="<upstream-adaptorch-token>"
export ADAPTORCH_MCP_HTTP_AUTH_TOKEN="<client-facing-mcp-token>"

adaptorch-mcp \
  --transport http \
  --base-url https://adaptorch.com \
  --http-host 127.0.0.1 \
  --http-port 8765
```

Authenticated health check:

```bash
python - <<'PY'
import os
from urllib.request import Request, urlopen

request = Request(
    "http://127.0.0.1:8765/mcp/health",
    headers={"Authorization": f"Bearer {os.environ['ADAPTORCH_MCP_HTTP_AUTH_TOKEN']}"},
)
with urlopen(request) as response:
    print(response.read().decode("utf-8"))
PY
```

The listener binds loopback only and caps concurrent connections at
`ADAPTORCH_MCP_MAX_SSE_SUBSCRIBERS` (engine default 64) plus 64 for ordinary
requests; beyond that it answers 503 instead of queueing unbounded work. Shutdown
waits at most 10 seconds for open streams, and responses carry no `server` header.

## Network and transport notes

| Path | Transport | Behaviour |
| --- | --- | --- |
| SDK / `adaptorchctl` → control plane | HTTPS (TCP) | `GET`/`HEAD` reuse an idle keep-alive connection for up to 4 s while its socket shows no EOF. `POST`/`PUT` always open a fresh connection and are sent once. A read whose reused connection the peer had already closed is written once more on a new connection; a timeout is never re-sent. |
| Local MCP connector → control plane | HTTPS (TCP) | The same keep-alive handlers, so the engine's run polling no longer pays a TCP and TLS handshake per status read. |
| MCP client ↔ local wrapper | stdio, or stdio over SSH | Newline JSON-RPC; see [stdio over SSH](#stdio-over-ssh). |
| MCP client ↔ local wrapper | HTTP on loopback (TCP) | Bearer token, bounded concurrency, 10 s graceful shutdown. |

TLS uses the system trust store with certificate and hostname verification and
refuses anything older than TLS 1.2. Ambient `HTTP(S)_PROXY` variables and redirects
are still ignored; `SSL_CERT_FILE` still selects a private CA bundle. On Linux the
client acknowledges response segments immediately, so a server that leaves Nagle on
cannot stall a reused connection on the 40 ms delayed-ACK timer.

Measured on loopback HTTPS (100 sequential reads, this source revision): 4.1-5.6 ms
per read with a new connection per request, 0.4-0.6 ms with keep-alive. Across a real
network the saving per read is the TCP and TLS handshake round trips. Parsing a 3 MB,
5,000-run list page dropped from 268 ms to 129 ms. These are local micro-benchmarks,
not end-to-end claims.

There is no UDP transport: MCP defines stdio and Streamable HTTP, and every
AdaptOrch API is HTTP over TCP. HTTP/3 (QUIC) is not available in the standard
library this client is limited to.
