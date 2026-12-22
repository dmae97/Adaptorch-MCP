# adaptorch-mcp

For hosted GraphRAG, set `ADAPTORCH_CONTROL_PLANE_TOKEN` to your tenant API
key in the host environment and run `adaptorch-mcp --transport stdio`. Call
`adaptorch_navigate_evidence` with `question`, `tenant_id`, `workspace_id` and
`evidence_pack`. The pack goes to AdaptOrch. Use only approved evidence.
Save the JSON text at `result.content[0].text` as a private file to open in
the matching dashboard workspace. Do not save the JSON-RPC wrapper.

Run responses may expose versioned `verification_diagnostics` as bounded
observations, including an untrusted `project_report` from explicit PDF checks.
`verification_diagnostics_schema_version` is `verification.diagnostics/v1`.
Only closed codes, source, scope and four allowlisted tool names survive remote
projection. Logs remain redacted; malformed optional metadata is dropped while
the original result survives.

Installable **remote-only** Model Context Protocol (MCP) server and Python client for [AdaptOrch](https://adaptorch.com) — bringing DAG topology routing, multi-model synthesis, `run-output.v1` / `run-generation.v1` generation-limit observations, and verifiable execution receipts to Claude Code, Codex, Grok Build (formerly Cursor), Gemini CLI, Devin Desktop (formerly Windsurf) and Kimi Code.

The package forwards a restricted MCP surface to the hosted control plane over authenticated JSON-RPC. It does not install or execute the private AdaptOrch engine. Routing, synthesis, policy and execution remain on the server. The client forwards only tools on its own list. With a key the service decides which of them you see.

## Benchmarks (measured)

These are internal evaluations and do not measure hosted review accuracy or paid plan performance.

Interactive Three.js OFF vs ON drag-wipe comparator and live benchmark data: **[adaptorch.com/#proof](https://adaptorch.com/#proof)** · **[adaptorch.com/#onoff-bench](https://adaptorch.com/#onoff-bench)**.

### GPT LUNA (`gpt-6-luna`) — Math accuracy vs 3x majority vote (`n = 351` paired units)

![AdaptOrch.com measured proof dashboard](https://raw.githubusercontent.com/dmae97/Adaptorch-MCP/main/assets/onoff-bench-h2h.svg)

| Benchmark | n | OFF (1 call) | VOTE x3 | AdaptOrch ON | ON - OFF | ON - VOTE | OFF tok/Q | VOTE tok/Q | ON tok/Q |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| AIME 2025 | 111 | 57.7% | 58.6% | **73.9%** | +16.2 pp | +15.3 pp | 1,110 | 3,308 | **3,129** |
| AIME 2026 | 120 | 65.8% | 67.5% | **78.3%** | +12.5 pp | +10.8 pp | 1,095 | 3,182 | **3,076** |
| HMMT Feb 2025 | 120 | 43.3% | 45.8% | **56.7%** | +13.3 pp | +10.8 pp | 1,188 | 3,719 | **3,468** |
| **Pooled** | **351** | **55.6%** | **57.3%** | **69.5%** | **+14.0 pp** | **+12.3 pp** | **1,132** | **3,405** | **3,227** |

Per-problem sign tests (90 problems): ON vs OFF **35–4** (`p = 3.35e-07`); ON vs VOTE x3 **33–8** (`p = 0.000112`), using **5.2% fewer tokens than VOTE x3**. Scope: `gpt-6-luna` (requested model ID, Codex OAuth, default sampling); 351/360 matched units (9 excluded for missing direct samples; no majority on 131 complete VOTE units); ON includes recovered no-answer timeouts; not an official leaderboard result.

### Three.js WebGL scenes — OFF (1 call) vs AdaptOrch ON (9 scenes)

| Metric | OFF (1 direct call) | AdaptOrch ON (`draft -> review -> final`) |
| --- | --- | --- |
| Zero-error renders | **7 / 9** | **9 / 9** |
| Output tokens / wall time | 135,557 tok / 4,823 s | 359,102 tok (2.65x) / 13,409 s (2.78x) |

OFF failed on `threejs-voxel-world` (GLSL reserved word `patch` shader crash) and `threejs-rubik-cstech` (`THREE is not defined` build script instead of HTML); AdaptOrch ON rendered **9/9 scenes with 0 browser errors** (headless Chrome + SwiftShader software WebGL, 1 run per prompt; not a blind quality evaluation). Side-by-side OFF vs ON screenshots and full 9-scene table in the [benchmark notes](https://github.com/dmae97/Adaptorch-MCP/blob/main/docs/benchmarks.md#2-threejs-webgl-scenes--off-1-direct-call-vs-adaptorch-on) and live at [adaptorch.com/#proof](https://adaptorch.com/#proof).

## Install

You need Python 3.11 or 3.12. On a newer Python, `pip` reports `No matching distribution found`. Use the `uvx` command below there.

```bash
pip install --upgrade "adaptorch-mcp>=0.6.5,<0.7"
adaptorch-mcp-client --help
```

Use `adaptorch-mcp-client` to select this remote client explicitly. The
`adaptorch-mcp` launcher name is retained for compatibility.

One-shot with `uvx`, without an engine checkout:

```bash
uvx --from "adaptorch-mcp>=0.6.5,<0.7" adaptorch-mcp-client --help
```

For contributors inside this monorepo:

```bash
uv sync --all-packages --extra dev
uv run adaptorch-mcp-client --help
```

## Run stdio MCP

Use stdio for Claude Code, Claude Desktop, and other local MCP hosts. The upstream token is the AdaptOrch API key issued at `https://adaptorch.com/app/api-keys` (`ado_live_*`, or `ado_test_*` for test mode; legacy `ak_*` keys remain accepted).

```bash
export ADAPTORCH_CONTROL_PLANE_TOKEN="<ado_live_your-key>"
adaptorch-mcp-client --transport stdio --base-url https://adaptorch.com --timeout-seconds 130
```

`adaptorch_run` waits up to 120 seconds for a result. Without `--timeout-seconds` the client stops waiting after 10 seconds, although the run may still be in progress.

For a BYOK-only control plane, configure the provider credential in the MCP process environment:

```bash
export ADAPTORCH_MCP_PROVIDER="openai"
export ADAPTORCH_MCP_PROVIDER_MODEL="gpt-4.1-mini"
export ADAPTORCH_MCP_PROVIDER_API_KEY="<provider-api-key>"
```

The key is never exposed as an MCP tool argument or JSON body field. It is sent only with calls that need a model, such as `adaptorch_run`, and omitted from status, artifact, usage, and catalog requests. The client's own error messages never contain it. Error text that comes from the service is not searched for it. Provider credentials are forwarded only to the configured AdaptOrch service.

Runs submitted through this wrapper are stamped `metadata.connector_source="mcp"` by the engine, so they appear in the dashboard MCP status card and `https://adaptorch.com/app/runs` for the key's tenant.

## Run HTTP MCP

Use HTTP for local gateways, reverse proxies, or remote MCP clients. It needs an extra: `pip install "adaptorch-mcp[http]>=0.6.5,<0.7"`. Keep the client-facing MCP token separate from the upstream AdaptOrch token.

```bash
export ADAPTORCH_CONTROL_PLANE_TOKEN="<upstream-adaptorch-token>"
export ADAPTORCH_MCP_HTTP_AUTH_TOKEN="<client-facing-mcp-token>"  # must differ from upstream

adaptorch-mcp-client \
  --transport http \
  --base-url https://adaptorch.com \
  --http-host 127.0.0.1 \
  --http-port 8765 \
  --http-auth-token "$ADAPTORCH_MCP_HTTP_AUTH_TOKEN"
```

The health check requires the client-facing bearer token:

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

The built-in HTTP listener is loopback-only. Put an authenticated TLS reverse proxy in front of it for remote clients.

The listener accepts request bodies up to 1 MiB, answers 503 once 128 connections are open, waits at most 10 seconds for open requests on shutdown, and sends no `server` header. It does not check the `Origin` header.

## Connections to the control plane

In 0.6.5 every tool call is one `POST` to the service on a fresh connection and is sent once. Timeouts are never re-sent. Redirects and ambient proxies remain disabled, and TLS requires certificate verification and TLS 1.2 or newer.

## stdio over SSH

Run the wrapper on another host by letting SSH carry stdio. Keep `ADAPTORCH_CONTROL_PLANE_TOKEN` in that host's environment (SSH does not forward it unless `SendEnv`/`AcceptEnv` allow it), use `ssh -T`, and keep remote login scripts silent: any banner on stdout breaks JSON-RPC framing.

```bash
adaptorch-mcp-smoke --api-token placeholder \
  --command "ssh -T build-host /opt/adaptorch/bin/adaptorch-mcp" \
  --base-url https://adaptorch.com
```

The command insists on a key in your local shell, although SSH does not forward it. A placeholder is enough. The smoke reports non-JSON stdout with that hint, without echoing the line, and reads each response straight from the pipe, so an SSH session that keeps stdout open after answering no longer causes a false timeout. The appended `--transport stdio --base-url ... --stdio-framing newline` arguments travel through SSH to the remote command.

## CLI reference

| Command | Purpose | Important options |
| --- | --- | --- |
| `adaptorch-mcp-client` (`adaptorch-mcp` legacy alias) | Start the stdio or HTTP MCP server. | `--transport {stdio,http}`, `--base-url`, `--api-token`, `--timeout-seconds`, `--stdio-framing`, `--http-host`, `--http-port`, `--http-auth-token` |
| `adaptorch-mcp-doctor` | Print redacted local diagnostics. | `--json`, `--strict` |
| `adaptorch-mcp-smoke` | Verify stdio `initialize` + `tools/list`. | `--command`, `--base-url`, `--api-token`, `--timeout-seconds`, repeatable `--expected-tool` |

For `adaptorch-mcp`, the public wrapper resolves the control-plane URL in this order: explicit `--base-url`, then trimmed/validated `ADAPTORCH_CONTROL_PLANE_BASE_URL`, then the hosted fallback `https://adaptorch.com`. `adaptorch-mcp-smoke` uses the same order and hosted fallback. Pass `--base-url` explicitly in checked-in MCP client configs for reproducible behavior.

## Environment variables

| Variable | Purpose | Notes |
| --- | --- | --- |
| `ADAPTORCH_CONTROL_PLANE_TOKEN` | Upstream AdaptOrch API key (`ado_live_*`/`ado_test_*`, legacy `ak_*`) from `/app/api-keys`. | Required unless `--api-token` is passed. |
| `ADAPTORCH_CONTROL_PLANE_BASE_URL` | Base URL used when `--base-url` is omitted. | Trimmed and validated as HTTP(S); do not embed credentials. |
| `ADAPTORCH_MCP_PROVIDER` | BYOK provider name, or `auto`. | Set with `ADAPTORCH_MCP_PROVIDER_MODEL`; sent only with calls that need a model. `auto` uses the one provider whose own key variable is set (`OPENAI_API_KEY`, `ANTHROPIC_API_KEY`, `GROQ_API_KEY`, `OPENROUTER_API_KEY`, `GOOGLE_API_KEY`, `XAI_API_KEY`, `OPENCODE_GO_API_KEY`, `OPENAI_CODEX_API_KEY`, `WORKBUDDY_API_KEY`, `DEEPSEEK_API_KEY`, `COMMANDCODE_API_KEY`) and fails closed otherwise. |
| `ADAPTORCH_MCP_PROVIDER_MODEL` | BYOK provider model. | Set with `ADAPTORCH_MCP_PROVIDER`; sent only with calls that need a model. |
| `ADAPTORCH_MCP_PROVIDER_API_KEY` | BYOK provider key. | Process-local and secret-safe. Required when `ADAPTORCH_MCP_PROVIDER` names a provider, unless you use the key command. Mutually exclusive with `ADAPTORCH_MCP_PROVIDER_API_KEY_COMMAND`. |
| `ADAPTORCH_MCP_PROVIDER_API_KEY_COMMAND` | Key from your own secret store. | Caller-owned command (no shell) printing only the key. Runs once, when the server starts. Restart the server to pick up a new key. |
| `ADAPTORCH_MCP_PROVIDER_AUTH_TYPE` | `api_key` or `oauth`. | OAuth currently supports explicit `openai_codex`. The service must support it too. |
| `ADAPTORCH_MCP_PROVIDER_ACCOUNT_ID` | Request-scoped OAuth account selection. | Forwarded as `X-Provider-Account-Id`, omitted from repr/errors; does not reuse the host account. |
| `ADAPTORCH_MCP_HTTP_AUTH_TOKEN` | Bearer token that clients use for the local HTTP server. | Required for HTTP and must differ from the upstream token. |
| `ADAPTORCH_MCP_EXPOSURE_PROFILE` | MCP exposure policy. | `remote` (default) or `full`. Both list the same tools in this client. |
| `ADAPTORCH_MCP_ALLOW_INSECURE_CONTROL_PLANE` | Affects only `adaptorch-mcp-doctor`. | The doctor then accepts a plain HTTP URL that is not loopback. The client still refuses it. |
| `ADAPTORCH_MCP_TIMEOUT_SECONDS` | Control-plane client timeout for app-factory usage. | The `adaptorch-mcp` command ignores it. Use `--timeout-seconds` there. |
| `ADAPTORCH_MCP_HTTP_HOST` / `ADAPTORCH_MCP_HTTP_PORT` | Names for your own scripts. | The `adaptorch-mcp` command does not read them. Pass the values as `--http-host` and `--http-port`. |

## Engine controls

Routing, synthesis and benchmark controls belong to the hosted engine. This client does
not read or forward their environment variables. As arguments of `adaptorch_run` you can
set `synthesis_mode`, `output_extractor` and `prefer_ensemble_singleton`.

## Tool surface

| Tool | Purpose |
| --- | --- |
| `adaptorch_run` | Submit an AdaptOrch task payload and optionally wait. |
| `adaptorch_get_run` | Read a run summary, optional bounded Correctness Wall view, and optional `run-output.v1` / `run-generation.v1` output (`include_output=true`) by `run_id`. |
| `adaptorch_get_artifacts` | Read artifact metadata for a run. |
| `adaptorch_list_runs` | List recent runs. |
| `adaptorch_cancel_run` | Request run cancellation (write/destructive; keep manually approved). |
| `adaptorch_route_topology` | Get hosted advice on the order of subtasks. No model call and no quota. |
| `adaptorch_navigate_evidence` | Turn source texts you send into a graph file for the AdaptOrch dashboard. |
| `adaptorch_server_metrics` | Read redacted metrics of the hosted MCP server. |
| `adaptorch_capabilities` | Read synthesis modes, topologies, extractors, verifier/VERA vocabularies, connectors, server features, and plan catalog. |
| `adaptorch_usage` | Read the calling tenant's usage window (plan level, period, used, limit, remaining, percentage). |
| `adaptorch_plan_catalog` | Read the hosted plan catalog: price, monthly run limit, seats and trial days per plan. |

`adaptorch_get_traces` is not available through this client, whatever `ADAPTORCH_MCP_EXPOSURE_PROFILE` says. Run diagnostics and telemetry are redacted, run-resource templates are hidden, completions are disabled, and server events are not broadcast to SSE subscribers.

For modern MCP clients, `adaptorch_get_run` advertises a closed `outputSchema` and returns `structuredContent` reconstructed from the wrapper's own allowlist projection. Its optional `correctness_wall` is bounded advisory observability from the hosted engine. Even a `PASS` verdict is not a correctness proof, active-selector decision, or authorization to apply a candidate; inspect its `claim_boundary` and `recommended_action`.

For a control plane with the new `modelstudio-maas` provider, see
[ModelStudio Token Plan](https://github.com/dmae97/Adaptorch-MCP/blob/main/docs/modelstudio-token-plan.md). This is a
source-checkout integration, not a claim that the hosted service has been upgraded.

## Security boundary

The hardened defaults reduce direct algorithm-oracle, transport, and token-confusion risk. They do not provide DRM: reverse engineering cannot be made impossible for distributed Python code or a queryable black-box service. Keep proprietary algorithms and rate-limit/model-extraction defenses on the hosted control plane.

Control-plane URLs require HTTPS. Plain HTTP is accepted only for exact loopback addresses. `ADAPTORCH_MCP_ALLOW_INSECURE_CONTROL_PLANE` does not change this. The HTTP MCP listener itself accepts only loopback binds.

## Diagnostics and smoke tests

```bash
adaptorch-mcp-doctor
adaptorch-mcp-doctor --json
adaptorch-mcp-doctor --strict
```

The doctor command reports package availability, expected MCP tools, redacted environment metadata, and `controlPlane` base-url plus transport-policy validity without printing token values. The control-plane token entry adds `formatRecognized` (prefix check against the dashboard `ado_*`/`ak_*` key contract, booleans only). The command exits with 1 for an invalid exposure profile, a malformed URL or a plain HTTP URL that is not loopback. `--strict` also requires `ADAPTORCH_CONTROL_PLANE_TOKEN` to be set.

```bash
export ADAPTORCH_CONTROL_PLANE_TOKEN="<ado_live_your-key>"
adaptorch-mcp-smoke --base-url https://adaptorch.com
```

Expected JSON includes `"ok": true`, `adaptorch_plan_catalog`, and the expected core tool subset. If no base URL is supplied, smoke targets `https://adaptorch.com`. Add repeatable `--expected-tool <name>` flags when validating a specific hosted/core release.

## Example configs

- `../../examples/claude_desktop_config.json`
- `../../examples/omk.mcp.json`
- `../../examples/mcp-http.env.example`

Checked-in examples use placeholders or environment interpolation. Fill real URLs and tokens only in local, uncommitted config files. For shared or production clients, avoid auto-approving run, artifact, and trace readers unless those payloads are already sanitized.

## HTTP app factory

`create_default_mcp_http_app()` returns the local HTTP server as an ASGI app. It needs the `http` extra: `pip install "adaptorch-mcp[http]>=0.6.5,<0.7"`. Set both tokens in the environment.

```bash
export ADAPTORCH_CONTROL_PLANE_TOKEN="<upstream-adaptorch-token>"
export ADAPTORCH_CONTROL_PLANE_BASE_URL="https://adaptorch.com"
export ADAPTORCH_MCP_HTTP_AUTH_TOKEN="<client-facing-mcp-token>"  # distinct from upstream
```

```python
from adaptorch_mcp import create_default_mcp_http_app

app = create_default_mcp_http_app()
```

## License

Proprietary — Copyright ClassicMate. All rights reserved. See [LICENSE](https://github.com/dmae97/Adaptorch-MCP/blob/main/LICENSE).
