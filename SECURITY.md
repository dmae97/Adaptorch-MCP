# Security Policy

## Supported Versions

| Version | Supported |
| --- | --- |
| `0.6.x` | yes |
| `< 0.6` | no |
| `main` | yes |

Security fixes target the latest public release and the `main` branch.

## Reporting a Vulnerability

Please report security issues privately by email: `ict03@rfems.com`.

Do not open a public issue for suspected secrets, authentication bypasses, transport vulnerabilities, prompt/artifact disclosure, or control-plane credential exposure. We aim to acknowledge credible reports within 3 business days and to triage their severity within 7.

## Secret Handling

- Never commit `.env`, API keys, bearer tokens, private keys, or MCP client tokens.
- Example configs in this repository use placeholders or environment interpolation only.
- Keep real URLs and tokens in local, uncommitted config files.
- Production MCP HTTP should use a separate `ADAPTORCH_MCP_HTTP_AUTH_TOKEN` from the upstream AdaptOrch control-plane token.
- The HTTP transport binds loopback only. To reach it from another machine, put a trusted reverse proxy with TLS in front of it.

## Transport Notes

- stdio is intended for local MCP clients.
- HTTP transport requires a bearer token for MCP calls and the health check. `/docs`, `/redoc` and `/openapi.json` answer without one and describe only those two routes. The transport does not check the `Origin` header, so put a reverse proxy that does in front of it before a browser can reach it.
- Request bodies are limited to 1 MiB. No environment variable changes this.
- Avoid auto-approving run, artifact, and trace readers in shared or production MCP clients unless those payloads are sanitized.
- The built-in HTTP listener binds loopback only, answers 503 once 128 connections are open, and omits the `server` header.
- Outbound SDK, CLI and connector HTTPS verifies certificates and hostnames and requires TLS 1.2 or newer. Ambient proxy variables and redirects are ignored, so credentials never follow a redirect or an unexpected proxy.
- In the SDK and CLI, keep-alive connections are reused only for `GET`/`HEAD`. Run submission and cancellation always use a fresh connection and are never re-sent; a read is re-sent once only when its reused idle connection was already closed by the server.
- For stdio over SSH, keep tokens in the remote host environment rather than in the SSH command line, which other local users can see in the process list.

## Accuracy and Benchmark Data Hygiene

Engine algorithm controls (e.g. `ADAPTORCH_REPRODUCIBLE`, `ADAPTORCH_PAPER_SEMANTIC_WEIGHT`, `ADAPTORCH_ROUTER_ACCURACY_GATE`) belong to the hosted engine; the client does not read or forward them. When sharing accuracy reports, benchmark corpora, traces, artifacts, prompts, and outputs, remove tenant data, credentials, file-system secrets, and private source snippets first.
