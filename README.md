# AdaptOrch MCP

**Hand a hard task from your coding agent to a hosted multi-step run. Then read back what ran.**

[Connect](#connect) · [Tools](#tools) · [What a result means](#what-a-result-means) · [Your data](#where-your-data-goes) · [Configuration](docs/configuration.md) · [한국어 CLI 가이드](docs/adaptorchctl-usage.ko.md)

[![PyPI adaptorch-mcp](https://img.shields.io/pypi/v/adaptorch-mcp?style=flat-square&logo=pypi&logoColor=white)](https://pypi.org/project/adaptorch-mcp/) [![AdaptOrch MCP on Glama](https://glama.ai/mcp/servers/dmae97/Adaptorch-MCP/badges/score.svg)](https://glama.ai/mcp/servers/dmae97/Adaptorch-MCP)

![Your coding agent submits a prompt or a set of subtasks. The hosted run plans the order, calls the models you set up and combines their answers. The run record keeps status, output and artifacts, and your agent reads it back by run ID. A finished run is not a passed test.](assets/mcp-run-flow.svg)

AdaptOrch MCP connects Claude Code, Cursor, Codex, Gemini CLI, VS Code and Windsurf to the hosted [AdaptOrch](https://adaptorch.com) service. Your agent submits a prompt or a set of dependent subtasks. The service plans the order, calls the models you configured, combines their answers and keeps a record. Any later session on the same account can read that record by run ID.

You need an AdaptOrch account. The Free plan covers 30 hosted runs a month and needs no credit card. Your model provider bills its tokens separately. Check the [current plans](https://adaptorch.com/pricing.txt).

> **Only want to check a pull request, or whether tests really ran?** You need neither this server nor an account. Use the [PR Guard](https://github.com/dmae97/adaptorch-action) GitHub Action or the [Agent Skills](https://github.com/dmae97/adaptorch-skills).

## Connect

First [create an account](https://adaptorch.com/app/signup) and a [service key](https://adaptorch.com/app/api-keys). The key starts with `ado_`. Keep it in your shell or your client's secret store. Never paste it into a chat.

### Claude Code, nothing to install

```bash
export ADAPTORCH_API_KEY="ado_..."
claude mcp add --transport http adaptorch https://adaptorch.com/mcp \
  --header "Authorization: Bearer ${ADAPTORCH_API_KEY}"
```

This lets your agent read usage, plans and existing runs. Try it without spending a run:

> Show my AdaptOrch usage and my recent runs. Do not submit a new run.

To let a run call a model, the service also needs your provider, model ID and provider key. Set the three variables, then add the server again:

```bash
export ADAPTORCH_MCP_PROVIDER="<provider>"
export ADAPTORCH_MCP_PROVIDER_MODEL="<model-id>"
export ADAPTORCH_MCP_PROVIDER_API_KEY="<provider-key>"
claude mcp remove adaptorch
claude mcp add --transport http adaptorch https://adaptorch.com/mcp \
  --header "Authorization: Bearer ${ADAPTORCH_API_KEY}" \
  --header "X-Provider: ${ADAPTORCH_MCP_PROVIDER}" \
  --header "X-Provider-Model: ${ADAPTORCH_MCP_PROVIDER_MODEL}" \
  --header "X-Provider-Key: ${ADAPTORCH_MCP_PROVIDER_API_KEY}"
```

Your shell expands these values, and Claude Code stores them in its configuration file. Keep that file private.

### Cursor, Codex, Gemini CLI, VS Code and Windsurf

Copy the snippet for your client from [adaptorch.com/mcp-docs](https://adaptorch.com/mcp-docs).

### Clients that only speak stdio

This needs [`uv`](https://docs.astral.sh/uv/):

```bash
export ADAPTORCH_CONTROL_PLANE_TOKEN="ado_..."
uvx --python 3.12 --from "adaptorch-mcp>=0.6.5,<0.7" adaptorch-mcp --transport stdio --base-url https://adaptorch.com
```

You can start it without a key to look at the tool list. Every tool call then fails with `ADAPTORCH_CONTROL_PLANE_TOKEN is not configured`.

### Plugins

```bash
claude plugin marketplace add dmae97/Adaptorch-MCP
claude plugin install adaptorch@adaptorch
```

The Claude Code plugin adds the tools and a skill that tells Claude when to use them. Set your keys with `/plugin configure adaptorch@adaptorch`. Kimi Code, Grok Build and Cursor plugins are in [agent platform integrations](docs/agent-platform-integrations.md).

## Tools

| Tool | What it does |
| --- | --- |
| `adaptorch_run` | Submit a prompt or subtasks. Spends plan quota and, with your provider key, model tokens. |
| `adaptorch_get_run` | Read one run by ID. Add `include_output=true` for the answer. |
| `adaptorch_list_runs` | List recent runs, newest first. |
| `adaptorch_get_artifacts` | List the files a run published. |
| `adaptorch_cancel_run` | Ask to stop a run that is still in flight. |
| `adaptorch_usage` | Show your plan, the period and the runs you have left. |
| `adaptorch_plan_catalog` | Read the current plans. |
| `adaptorch_capabilities` | List the options the service accepts right now. |
| `adaptorch_route_topology` | Get advice on the order of subtasks. No model call and no quota. |
| `adaptorch_navigate_evidence` | Turn evidence you send into a [graph for the dashboard](#reference). |
| `adaptorch_server_metrics` | Show call counts and latency for this server. |

Version 0.6.5 lists these eleven tools. Your account may also show `adaptorch_host_orchestrate`, where your own agent's model does the work and no provider key is needed, and `adaptorch_recheck_claim`, which checks one claim against quotes you supply. The list in your client is the authoritative one.

Keep `adaptorch_run` and `adaptorch_cancel_run` on manual approval. After a timeout, look for the run with `adaptorch_list_runs` before you submit again. The first submission may have succeeded.

## What a result means

| You see | It tells you | It does not tell you |
| --- | --- | --- |
| The run finished | The service completed its steps | That any test passed |
| Several models agree | They gave matching answers | That the answer is right |
| `verification_status: PASSED` | Every verifier check in that run passed | That the code is correct |
| `verification_status: NOT_RUN` | No verifier checked the result | That something is wrong |

`verification_status` is part of the evidence report. Read it with `client.get_evidence(run_id)` in the Python SDK. Hosted runs do not execute your repository's tests by default. Run those in your own CI.

## Where your data goes

- Prompts, subtasks and any context your agent attaches go to AdaptOrch and to the model provider you configured. Send only what you may share.
- The local client sends your provider key only with `adaptorch_run` and `adaptorch_recheck_claim`. It keeps the key out of tool schemas and request bodies and removes it from error messages. A client that connects directly over HTTP may send the headers you configured with every request.
- These packages are clients. They contain no orchestration engine.
- Read about [privacy](https://adaptorch.com/privacy), [data retention](https://adaptorch.com/data-retention), [transfer to model providers](https://adaptorch.com/llm-provider-data-transfer) and the [terms](https://adaptorch.com/terms).

## SDK and command line

| You want | Install | Guide |
| --- | --- | --- |
| Python code | `pip install adaptorch-client` | [Python SDK](packages/adaptorch-client/README.md) |
| A terminal | `pip install adaptorch-cli` | [`adaptorchctl`](packages/adaptorch-cli/README.md), [한국어](docs/adaptorchctl-usage.ko.md) |
| This MCP client as a package | `pip install adaptorch-mcp` | [Package README](packages/adaptorch-mcp/README.md) |

The MCP package needs Python 3.11 or 3.12. The other two need 3.11 or newer. The `adaptorch audit` command that writes local receipts belongs to a separate audit engine. None of these packages includes it.

## Reference

<details>
<summary><strong>Environment variables</strong></summary>

| Variable | Purpose | Notes |
| --- | --- | --- |
| `ADAPTORCH_CONTROL_PLANE_TOKEN` | Your AdaptOrch service key. | Required unless `--api-token` is passed. |
| `ADAPTORCH_CONTROL_PLANE_BASE_URL` | Base URL used when `--base-url` is omitted. | Trimmed and validated as HTTP(S). Do not embed credentials. |
| `ADAPTORCH_MCP_PROVIDER` | Model provider name, or `auto`. | Set with `ADAPTORCH_MCP_PROVIDER_MODEL`. `auto` uses the one provider whose own key variable is set (`OPENAI_API_KEY`, `ANTHROPIC_API_KEY`, `GROQ_API_KEY`, `OPENROUTER_API_KEY`, `GOOGLE_API_KEY`, `XAI_API_KEY`, `OPENCODE_GO_API_KEY`, `OPENAI_CODEX_API_KEY`, `WORKBUDDY_API_KEY`, `DEEPSEEK_API_KEY`, `COMMANDCODE_API_KEY`) and fails closed otherwise. |
| `ADAPTORCH_MCP_PROVIDER_MODEL` | Exact model ID. | Set with `ADAPTORCH_MCP_PROVIDER`. |
| `ADAPTORCH_MCP_PROVIDER_API_KEY` | Provider key or OAuth access token. | Optional only for keyless providers. |
| `ADAPTORCH_MCP_PROVIDER_API_KEY_COMMAND` | Your own helper that prints a fresh token. | Mutually exclusive with the static key. Called once per submission. |
| `ADAPTORCH_MCP_PROVIDER_AUTH_TYPE` | `api_key` or `oauth`. | OAuth currently supports explicit `openai_codex`. |
| `ADAPTORCH_MCP_PROVIDER_ACCOUNT_ID` | OAuth account ID. | Validated, hidden from errors, sent only on submission. |
| `ADAPTORCH_MCP_HTTP_AUTH_TOKEN` | Bearer token that clients use for a local HTTP server. | Keep it separate from your service key. |
| `ADAPTORCH_MCP_ALLOWED_ORIGINS` | Comma-separated HTTP origin allowlist. | Use with browser or remote HTTP clients. |
| `ADAPTORCH_MCP_MAX_PAYLOAD_SIZE_BYTES` | Maximum HTTP request body size. | Keep it bounded. |
| `ADAPTORCH_MCP_REQUEST_TIMEOUT_SECONDS` | HTTP request timeout. | Applies to the local HTTP server. |
| `ADAPTORCH_MCP_MAX_SSE_SUBSCRIBERS` | Maximum concurrent SSE subscribers. | |
| `ADAPTORCH_MCP_TIMEOUT_SECONDS` | Control-plane client timeout. | Useful when embedding the ASGI app. |

**OAuth.** `openai_codex` accepts an OAuth access token that you own, with `ADAPTORCH_MCP_PROVIDER_AUTH_TYPE=oauth` and `ADAPTORCH_MCP_PROVIDER_ACCOUNT_ID=<your-account-id>`. Login and refresh stay on your side. Never send refresh tokens, cookies or a whole auth file.

More in [configuration](docs/configuration.md).

</details>

<details>
<summary><strong>Commands and diagnostics</strong></summary>

| Command | Purpose | Important options |
| --- | --- | --- |
| `adaptorch-mcp` | Start the stdio or HTTP MCP server. | `--transport {stdio,http}`, `--base-url`, `--api-token`, `--timeout-seconds`, `--stdio-framing`, `--http-host`, `--http-port`, `--http-auth-token` |
| `adaptorch-mcp-doctor` | Print local diagnostics with secrets removed. | `--json`, `--strict` |
| `adaptorch-mcp-smoke` | Check stdio `initialize` and `tools/list`. | `--command`, `--base-url`, `--api-token`, `--timeout-seconds`, repeatable `--expected-tool` |

`adaptorch-mcp` takes the service URL from `--base-url`, then from `ADAPTORCH_CONTROL_PLANE_BASE_URL`, then falls back to `https://adaptorch.com`. A successful `tools/list` proves that the server starts. It does not prove authentication or model execution.

See [transports](docs/transports.md) for stdio over SSH, a local HTTP server and network behavior.

</details>

<details>
<summary><strong>Run options</strong></summary>

Ask `adaptorch_capabilities` which values the service accepts before you set `synthesis_mode` or `output_extractor`. The [tool reference](docs/tools.md) lists every field.

The hint `prefer_ensemble_singleton` accepts `true`, `false` or `null`. An explicit `false` turns the automatic preference off, and `null` or no value leaves the choice to the service.

`adaptorch_get_run` with `include_output=true` reports provider token limits (`limit_observed`, `stop_observed` or `unknown`) separately from text that was clipped for display.

The engine's own benchmark and operator controls are in [run controls](docs/run-controls.md).

</details>

<details>
<summary><strong>GraphRAG dashboard graph</strong></summary>

The 0.6.5 clients share one hosted tool. Get the tenant and workspace from the [GraphRAG dashboard](https://adaptorch.com/app/graphrag-poc). Send only approved, de-identified text. The result includes all submitted source text.

- [CLI](packages/adaptorch-cli/README.md): `adaptorchctl navigate` with `--tenant-id`, `--workspace-id` and `--output graph.json`.
- [Python SDK](packages/adaptorch-client/README.md): `client.build_workspace_graph(...)`.
- [MCP](packages/adaptorch-mcp/README.md): `adaptorch_navigate_evidence`.

Open the JSON file in the matching dashboard. A workspace label grants no access to stored documents. A link does not establish that an answer is true.

</details>

<details>
<summary><strong>Benchmarks and research</strong></summary>

- [Measured benchmarks](docs/benchmarks.md), with sample sizes, scope and the runs that did not pass their own gates. These are our own runs, not leaderboard results.
- Paper: [arXiv 2602.16873](https://arxiv.org/abs/2602.16873), with a [summary](https://adaptorch.com/research/) of how it relates to the hosted service.

</details>

<details>
<summary><strong>More guides</strong></summary>

- Setup: [Claude Code](https://adaptorch.com/integrations/claude-code/), [Cursor](https://adaptorch.com/integrations/cursor/), [Codex](https://adaptorch.com/integrations/codex/), [all clients and versions](https://adaptorch.com/clients/)
- Reviewing agent code: [Verify AI-generated code](https://adaptorch.com/verify-ai-generated-code/), [Check a patch](https://adaptorch.com/ai-generated-patch-verification/), [Compare review tools](https://adaptorch.com/compare/ai-pr-review-tools/)
- For agents: [llms.txt](https://adaptorch.com/llms.txt)
- For maintainers: [development](docs/development.md), [service boundary](docs/remote-service-distribution.md), [publishing](docs/publishing.md), [changelog](CHANGELOG.md)

</details>

## Help

Run `adaptorch-mcp-doctor --json`, check that it shows no secrets, and [open an issue](https://github.com/dmae97/Adaptorch-MCP/issues) with the output. Report security problems as described in [SECURITY.md](SECURITY.md).

## License

Proprietary. Copyright ClassicMate. All rights reserved. See [LICENSE](LICENSE).
