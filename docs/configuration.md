# Configuration

Since 0.6.0 `adaptorch-mcp` is a remote client. It forwards a fixed list of tools to the hosted service and does not load the engine.

## Required Environment

| Variable | Required | Purpose |
| --- | --- | --- |
| `ADAPTORCH_CONTROL_PLANE_TOKEN` | yes unless `--api-token` is passed | Upstream AdaptOrch bearer token or cloud API key |
| `ADAPTORCH_CONTROL_PLANE_BASE_URL` | no | Base URL used when `--base-url` is omitted; surrounding whitespace is ignored and non-empty values must be HTTP(S) URLs with a host |
| `ADAPTORCH_MCP_PROVIDER` | BYOK-only deployments | Provider name sent only while submitting a run; requires `ADAPTORCH_MCP_PROVIDER_MODEL`. `auto` picks the one provider whose key variable (`OPENAI_API_KEY`, `ANTHROPIC_API_KEY`, `GROQ_API_KEY`, `OPENROUTER_API_KEY`, `GOOGLE_API_KEY`, `XAI_API_KEY`, `OPENCODE_GO_API_KEY`, `OPENAI_CODEX_API_KEY`, `WORKBUDDY_API_KEY`, `DEEPSEEK_API_KEY`, `COMMANDCODE_API_KEY`) is set in the MCP process environment and fails closed, naming the variables, when none or more than one is |
| `ADAPTORCH_MCP_PROVIDER_MODEL` | BYOK-only deployments | Provider model sent only while submitting a run; requires `ADAPTORCH_MCP_PROVIDER` |
| `ADAPTORCH_MCP_PROVIDER_API_KEY` | Credentialed BYOK providers | Process-local provider key. Required when `ADAPTORCH_MCP_PROVIDER` names a provider, unless you use the key command. Mutually exclusive with `ADAPTORCH_MCP_PROVIDER_API_KEY_COMMAND` |
| `ADAPTORCH_MCP_PROVIDER_API_KEY_COMMAND` | Keys kept in a secret store | Local command (no shell) whose stdout is the provider key. It runs once, when the server starts |
| `ADAPTORCH_MCP_HTTP_AUTH_TOKEN` | HTTP only | Client-facing bearer token for MCP HTTP |

Base-url resolution differs by entrypoint:

| Entrypoint | Resolution when `--base-url` is omitted | Default with no env |
| --- | --- | --- |
| `adaptorch-mcp` | `ADAPTORCH_CONTROL_PLANE_BASE_URL` after trimming/validation, then hosted fallback | `https://adaptorch.com` |
| `adaptorch-mcp-smoke` | `ADAPTORCH_CONTROL_PLANE_BASE_URL`, then hosted fallback | `https://adaptorch.com` |
| `create_default_mcp_http_app()` | `ADAPTORCH_CONTROL_PLANE_BASE_URL`, then hosted fallback | `https://adaptorch.com` |

Pass `--base-url` explicitly in checked-in MCP client configs for reproducible behavior. Do not embed credentials in base URLs; use token environment variables instead.

The connector sends `ado_*` tenant keys as `X-API-Key`; other control-plane tokens use `Authorization: Bearer <token>`. Provider credentials are separate from tenant authentication.

For the Singapore subscription endpoint, see [ModelStudio Token Plan](modelstudio-token-plan.md).
It requires a control-plane engine with the `modelstudio-maas` provider; a client upgrade
alone does not upgrade the server.

## BYOK provider credentials

A BYOK-only control plane returns `401 byok_credentials_required` unless run submission includes provider credentials. Configure them in the MCP process environment rather than in a tool argument:

```bash
export ADAPTORCH_MCP_PROVIDER="openai"
export ADAPTORCH_MCP_PROVIDER_MODEL="gpt-4.1-mini"
export ADAPTORCH_MCP_PROVIDER_API_KEY="<provider-api-key>"
```

If the provider's own key variable is already in the environment, `auto` reads it
instead of a copy. The model is still yours to name; `ADAPTORCH_MCP_PROVIDER_API_KEY`
is refused alongside `auto` because the wrapper could not tell which provider it
belongs to:

```bash
export OPENAI_API_KEY="<provider-api-key>"      # exactly one provider key present
export ADAPTORCH_MCP_PROVIDER="auto"
export ADAPTORCH_MCP_PROVIDER_MODEL="gpt-4.1-mini"
```

The wrapper fails closed when provider/model are incomplete, when `auto` finds no
provider key or more than one (the message names the variables, never a value). The key is excluded from repr output, MCP schemas, JSON request bodies, status/artifact/usage requests, and error text. It is sent only with calls that need a model, such as `adaptorch_run`, as `X-Provider-Key`; provider and model use `X-Provider` and `X-Provider-Model`. The control plane uses the credential for that request and does not store it, while the local MCP process retains its environment until shutdown.

`ADAPTORCH_MCP_PROVIDER_API_KEY_COMMAND` reads the key from your own secret store
instead of an environment variable. The command is tokenized with `shlex.split`,
executed without a shell, and must print exactly the key on stdout. Its stderr and
exit details never reach tool responses. It runs once, when the server starts, so
restart the server to pick up a new key. It is mutually exclusive with
`ADAPTORCH_MCP_PROVIDER_API_KEY` and refused with `ADAPTORCH_MCP_PROVIDER=auto`.

```bash
export ADAPTORCH_MCP_PROVIDER="openai"
export ADAPTORCH_MCP_PROVIDER_MODEL="gpt-4.1-mini"
export ADAPTORCH_MCP_PROVIDER_API_KEY_COMMAND="pass show openai/api-key"
```

For Anthropic models, use an API key from the [Claude Console](https://platform.claude.com/).
Do not use a Claude subscription token. Anthropic
[does not permit](https://code.claude.com/docs/en/legal-and-compliance) third-party services
to route requests through Free, Pro, Max or Ultra plan credentials.

The published client does not support a fallback provider. It refuses to start when one is set.

For source parity against an unreleased engine checkout, run `make engine-local ENGINE_PATH=../adaptorch` before `make check`.

## HTTP Environment

The local HTTP server needs an extra: `pip install "adaptorch-mcp[http]"`. Its limits are fixed:
request bodies up to 1 MiB, 300 seconds per request, and 503 once 128 connections are open. It
has no SSE stream and does not check the `Origin` header.

| Variable | Purpose |
| --- | --- |
| `ADAPTORCH_MCP_TIMEOUT_SECONDS` | Control-plane client timeout for embedded/app-factory usage. The `adaptorch-mcp` command ignores it. Use `--timeout-seconds` there. |
| `ADAPTORCH_MCP_HTTP_HOST` / `ADAPTORCH_MCP_HTTP_PORT` | Shell/template values for `--http-host` and `--http-port`; CLI flags are authoritative. |

## Engine-delegated optional algorithm controls (latest)

These controls belong to the hosted `adaptorch` engine. `adaptorch-mcp` does not read or
forward the environment variables below. Of the controls listed here, only
`prefer_ensemble_singleton` can be set from this client, as an argument of `adaptorch_run`.

### Environment controls

| Variable | Scope | Notes |
| --- | --- | --- |
| `ADAPTORCH_REPRODUCIBLE` | Benchmark/eval beta | Fixes benchmark clock/RNG sources and canonicalizes record timing/path fields. It does not cover live-provider outputs, parallel-suite record order, cassettes, traces, or report timing aggregates. |
| `ADAPTORCH_ROUTER_ACCURACY_GATE` | Online router | `point` is the default; `wilson` compares learned-router adoption against a Wilson lower bound. Advanced/operator use. |
| `ADAPTORCH_PAPER_SEMANTIC_WEIGHT` | Synthesis | Default is `0.35`. Nonzero semantic weight, plus CJK/Hangul inputs, use Python scoring rather than the native fast path. |

### Engine API/config controls

| Control | Scope | Notes |
| --- | --- | --- |
| `manifest_canonical_sha256` | Benchmark manifest | Importable as `adaptorch.benchmarking.manifest_canonical_sha256`; hashes canonical nonvolatile manifest fields. |
| `pass_rate_credit` | Quality signal | Opt-in partial credit in `adaptorch.quality_signal.compute_quality`; do not claim it changes `AdaptOrchEngine` router feedback by default. |
| `quality_signal` | Online-router learning | Exact-answer tokens are compared before fuzzy gold-label matching. |
| `prefer_multi_model_ensemble_singleton` | Routing threshold | Tri-state: unset auto-enables when at least two ensemble providers exist and synthesis mode is not `direct`, unless an explicit debate-singleton preference wins; explicit `false` disables the auto preference. |
| `prefer_ensemble_singleton` | MCP run hint | Tri-state hint (`true`/`false`/`null`) forwarded by MCP/benchmark run options; `false` is an explicit opt-out, `null`/omitted leaves the auto policy in charge. |
| Online-router knobs | Operator tuning | `retrain_window`, `min_loo_accuracy`, `min_posterior`, `quality_floor`, `use_quality_weights`, `use_failure_evidence`, `exploration_rate`, `max_observations`, `cv`, and `kfold_k`. |

## Common Flags

```bash
adaptorch-mcp --help
```

Important flags:

- `--transport stdio|http`
- `--base-url <url>`
- `--api-token <token>`
- `--timeout-seconds <float>`
- `--stdio-framing newline|content-length`
- `--http-host <host>`
- `--http-port <port>`
- `--http-auth-token <token>`

## Local stdio

```bash
export ADAPTORCH_CONTROL_PLANE_TOKEN="<your-token>"
adaptorch-mcp --transport stdio --base-url http://127.0.0.1:8000
```

## Production stdio

```bash
export ADAPTORCH_CONTROL_PLANE_TOKEN="<tenant-api-key>"
adaptorch-mcp --transport stdio --base-url https://adaptorch.com --timeout-seconds 130
```

## Local HTTP

```bash
export ADAPTORCH_CONTROL_PLANE_TOKEN="<upstream-token>"
export ADAPTORCH_MCP_HTTP_AUTH_TOKEN="<mcp-client-token>"
adaptorch-mcp \
  --transport http \
  --base-url https://adaptorch.com \
  --http-host 127.0.0.1 \
  --http-port 8765 \
  --http-auth-token "$ADAPTORCH_MCP_HTTP_AUTH_TOKEN"
```

Clients must call `/mcp` with:

```text
Authorization: Bearer <mcp-client-token>
```

## Diagnostics

```bash
adaptorch-mcp-doctor
adaptorch-mcp-doctor --json
adaptorch-mcp-doctor --strict
```

`adaptorch-mcp-doctor` is safe to paste into support tickets: token values are never printed, only whether each one is set and has a known format. The output does contain the path of your Python executable. JSON output includes a `controlPlane` block with the default URL, redacted environment URL, resolved URL, source (`env` or `hosted-default`), and invalid-env status.

## stdio Smoke Test

```bash
export ADAPTORCH_CONTROL_PLANE_TOKEN="<your-token>"
adaptorch-mcp-smoke --base-url https://adaptorch.com
```

The command starts `adaptorch-mcp --transport stdio`, sends `initialize` and `tools/list`, then verifies the expected core tool subset. When neither `--base-url` nor `ADAPTORCH_CONTROL_PLANE_BASE_URL` is set, smoke targets the hosted service `https://adaptorch.com`, like the wrapper; pass `--base-url http://127.0.0.1:8000` for a local control plane. Add repeatable `--expected-tool <name>` flags when validating a specific hosted/core release.

## Public Plan Catalog

AdaptOrch MCP exposes the hosted cloud plan catalog via:

- Tool: `adaptorch_plan_catalog`
- Resource: `adaptorch://plans/cloud`
- Capability field: `cloud_plan_catalog`

Prices, monthly run limits, seats and trial days change. Read them live from `https://adaptorch.com/v1/plans` or `https://adaptorch.com/pricing.txt`.
