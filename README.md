# AdaptOrch MCP

[![HOL Guard](https://hol.org/api/registry/badges/plugin?slug=dmae97%2Fadaptorch&metric=release&format=svg)](https://hol.org/registry/plugins/dmae97%2Fadaptorch?utm_source=hol_marketplace&utm_medium=plugins_badge&utm_campaign=plugins&utm_content=dmae97%2Fadaptorch)

**Give your coding agent a hosted place to run multi-part tasks, and a record of each run that any later session can read.**

[Connect](#connect) · [Tools](#tools) · [What a result means](#what-a-result-means) · [Your data](#where-your-data-goes) · [Benchmarks](docs/benchmarks.md) · [Configuration](docs/configuration.md) · [한국어 CLI 가이드](docs/adaptorchctl-usage.ko.md)

[![PyPI adaptorch-mcp](https://img.shields.io/pypi/v/adaptorch-mcp?style=flat-square&logo=pypi&logoColor=white)](https://pypi.org/project/adaptorch-mcp/)
[![dmae97/Adaptorch-MCP MCP server on Glama](https://glama.ai/mcp/servers/dmae97/Adaptorch-MCP/badges/score.svg)](https://glama.ai/mcp/servers/dmae97/Adaptorch-MCP)
[![AdaptOrch MCP connector on Glama](https://glama.ai/mcp/connectors/io.github.dmae97/adaptorch-mcp/badges/score.svg)](https://glama.ai/mcp/connectors/io.github.dmae97/adaptorch-mcp)

![Your coding agent submits a prompt or a set of subtasks. The hosted run plans the order, calls the model you set up and combines the answers. The run record keeps status, output and artifacts, and your agent reads it back by run ID. A finished run is not a passed test.](assets/mcp-run-flow.svg)

Your agent submits a prompt or a set of dependent subtasks to the hosted [AdaptOrch](https://adaptorch.com) service. The service plans the order, calls the model you configured, combines the answers and keeps a record. Any later session on the same account can read that record by run ID.

[Watch a recorded run, 48 seconds](https://adaptorch.com/demo/#short). It finishes, nothing evaluates the answer, and the record says both.

- **Worth a run:** a task whose later parts need earlier answers, a result that should go through a draft and a review, or work that another session must be able to look up.
- **Not worth a run:** a small edit or a single question. In [our own measurements](docs/benchmarks.md) a run used on average 2.6 to 2.9 times the tokens of one direct call. Single scenes ranged from 2.1 to 3.5 times.

You need an AdaptOrch account. The Free plan covers 30 hosted runs a month and needs no credit card. Your model provider bills its tokens separately. Check the [current plans](https://adaptorch.com/#pricing).

> **Only want to know whether tests really ran, or whether a change hid, skipped or rewrote one?** You need neither this server nor an account. Try the [test gate](https://github.com/dmae97/adaptorch-skills/blob/main/docs/test-gate.md) on your machine with Git, Python 3.10+ and [uv](https://docs.astral.sh/uv/):
>
> ```sh
> uvx --from git+https://github.com/dmae97/adaptorch-skills@v1.3.0 adaptorch-gate --demo
> ```
>
> The [PR Guard](https://github.com/dmae97/adaptorch-action) GitHub Action checks each pull request.

## Connect

First [create an account](https://adaptorch.com/app/signup) and a [service key](https://adaptorch.com/app/api-keys). The key starts with `ado_`. Keep it in your shell or your client's secret store. Never paste it into a chat.

### Claude Code, nothing to install

```bash
export ADAPTORCH_API_KEY="ado_..."
claude mcp add --transport http adaptorch https://adaptorch.com/mcp \
  --header 'Authorization: Bearer ${ADAPTORCH_API_KEY}'
```

Keep the single quotes. Claude Code then stores the name of the variable, not the key, and reads the value from the shell that starts it. Our website guide shows double quotes. They work too, but they write the key itself into `~/.claude.json`. Put the `export` line in your shell profile, or the key is missing in your next terminal.

This adds the server to the current project. Add `--scope user` to have it in all of them. Your agent can now read usage, plans and existing runs. Try it without spending a run:

> Show my AdaptOrch usage and my recent runs. Do not submit a new run.

The Free plan includes no model. To let a run call yours, set your provider, its model ID and its key, then add the server again:

```bash
export ADAPTORCH_MCP_PROVIDER="openai"
export ADAPTORCH_MCP_PROVIDER_MODEL="<model-id>"
export ADAPTORCH_MCP_PROVIDER_API_KEY="<provider-key>"
claude mcp remove adaptorch
claude mcp add --transport http adaptorch https://adaptorch.com/mcp \
  --header 'Authorization: Bearer ${ADAPTORCH_API_KEY}' \
  --header 'X-Provider: ${ADAPTORCH_MCP_PROVIDER}' \
  --header 'X-Provider-Model: ${ADAPTORCH_MCP_PROVIDER_MODEL}' \
  --header 'X-Provider-Key: ${ADAPTORCH_MCP_PROVIDER_API_KEY}'
```

The [reference](#reference) names the other providers.

### Codex, Grok Build and other clients

Follow the guide for [Codex](https://adaptorch.com/integrations/codex/) or [Cursor](https://adaptorch.com/integrations/cursor/), which is now called Grok Build. Both show where your provider, model ID and provider key go. The guides use their own variable names for these settings, so export the names they show. For Gemini CLI and VS Code, copy the snippet from [adaptorch.com/mcp-docs](https://adaptorch.com/mcp-docs). For Devin Desktop (formerly Windsurf), put the Windsurf snippet into `~/.config/devin/mcp_config.json` and write the key as `${env:ADAPTORCH_API_KEY}`. To let a run call a model there, add the three `X-Provider` headers shown above.

### Clients that only speak stdio

This needs [`uv`](https://docs.astral.sh/uv/). The local client reads the same service key from another variable:

```bash
export ADAPTORCH_CONTROL_PLANE_TOKEN="ado_..."
uvx --python 3.12 --from "adaptorch-mcp>=0.6.6,<0.7" adaptorch-mcp \
  --transport stdio --base-url https://adaptorch.com --timeout-seconds 130
```

Desktop clients usually want the same command as JSON:

```json
{
  "mcpServers": {
    "adaptorch": {
      "command": "uvx",
      "args": ["--python", "3.12", "--from", "adaptorch-mcp>=0.6.6,<0.7", "adaptorch-mcp", "--transport", "stdio", "--base-url", "https://adaptorch.com", "--timeout-seconds", "130"],
      "env": { "ADAPTORCH_CONTROL_PLANE_TOKEN": "ado_..." }
    }
  }
}
```

You can start it without a key to look at the tool list. Every tool call then fails with `ADAPTORCH_CONTROL_PLANE_TOKEN is not configured`.

### Plugins

```bash
claude plugin marketplace add dmae97/Adaptorch-MCP
claude plugin install adaptorch@adaptorch
```

Use the Claude Code plugin instead of `claude mcp add`, not on top of it. It needs [`uv`](https://docs.astral.sh/uv/) on your `PATH`. It adds the tools and a skill that tells Claude when to use them. Set your keys with `/plugin configure adaptorch@adaptorch`, then run `/reload-plugins`. Kimi Code and Grok Build plugins are in [agent platform integrations](docs/agent-platform-integrations.md).

## Tools

| Tool | What it does |
| --- | --- |
| `adaptorch_run` | Submit a prompt or subtasks. Spends plan quota and your model tokens. |
| `adaptorch_get_run` | Read one run by ID. Add `include_output=true` for the answer. |
| `adaptorch_list_runs` | List recent runs, newest first. |
| `adaptorch_get_artifacts` | List the files a run published. |
| `adaptorch_cancel_run` | Ask to stop a run that is still in flight. |
| `adaptorch_usage` | Show your plan, the period and the runs you have left. |
| `adaptorch_plan_catalog` | Read the current plans. |
| `adaptorch_capabilities` | List the options the service accepts right now. |
| `adaptorch_route_topology` | Get advice on the order of subtasks. No model call and no quota. |
| `adaptorch_navigate_evidence` | Turn source texts you send into a graph file for the AdaptOrch dashboard. |
| `adaptorch_server_metrics` | Show call counts and latency on the hosted server. |

Version 0.6.6 lists these eleven tools when no key is set. With a key the list comes from the service and can be longer. It can include `adaptorch_host_orchestrate`, where your own agent's model does the work and no provider key is needed. The list in your client is the authoritative one.

Keep `adaptorch_run` and `adaptorch_cancel_run` on manual approval.

**When a run takes longer than your client waits.** The stdio client gives up after 10 seconds unless you raise `--timeout-seconds`, and Claude Code gives an HTTP server 60 seconds to start answering. For longer work, ask your agent to submit with `wait_for_terminal=false` and to read the run later with `adaptorch_get_run`. After a timeout, look for the run with `adaptorch_list_runs` before you submit again. The first submission may have succeeded.

## What a result means

- **`status: SUCCEEDED`** says that the service finished its steps. It does not say that a test passed.
- **`evaluation_status: NOT_RUN`** says that nothing evaluated the answer. It does not say that something is wrong.
- **Several answers that agree** match each other. They can still be wrong.
- **`verification_status: PASSED`** says that every verifier check in that run passed. It does not say that the code is correct.

`verification_status` is part of the evidence report, which the MCP tools do not return. Read it with `adaptorchctl evidence show <run_id>` or with `client.get_evidence(run_id)` in the Python SDK.

Hosted runs do not execute your repository's tests by default. Run those in your own CI.

## Where your data goes

- Prompts, subtasks and any context your agent attaches go to AdaptOrch and to the model provider that the run uses. That is the provider you configured. If you configured none, it can be the hosted provider named on the [trust page](https://adaptorch.com/trust). Send only what you may share.
- The local client sends your provider key only with calls that need a model, such as `adaptorch_run`. It keeps the key out of tool schemas, request bodies and its own error messages. It does not search error text that comes from the service, so check that text before you share it. A client that connects directly over HTTP may send the headers you configured with every request.
- These packages only send requests to the service. You cannot host the service yourself from this repository.
- How long run records are kept depends on your plan and workspace settings. The [retention policy](https://adaptorch.com/data-retention) explains this and how deletion works.
- To remove the server, run `claude mcp remove adaptorch` and revoke the key on the [service key](https://adaptorch.com/app/api-keys) page. Run records stay on the service under that policy.
- Read about [privacy](https://adaptorch.com/privacy), [transfer to model providers](https://adaptorch.com/llm-provider-data-transfer) and the [terms](https://adaptorch.com/terms).

## SDK and command line

| You want | Install | Guide |
| --- | --- | --- |
| Python code | `pip install adaptorch-client` | [Python SDK](packages/adaptorch-client/README.md) |
| A terminal | `pip install adaptorch-cli` | [`adaptorchctl`](packages/adaptorch-cli/README.md), [한국어](docs/adaptorchctl-usage.ko.md) |
| This MCP client as a package | `pip install adaptorch-mcp` | [Package README](packages/adaptorch-mcp/README.md) |

The MCP package needs Python 3.11 or 3.12. The other two need 3.11 or newer.

## Reference

<details>
<summary><strong>Environment variables</strong></summary>

| Variable | Purpose | Notes |
| --- | --- | --- |
| `ADAPTORCH_CONTROL_PLANE_TOKEN` | Your AdaptOrch service key. | Required unless `--api-token` is passed. |
| `ADAPTORCH_CONTROL_PLANE_BASE_URL` | Base URL used when `--base-url` is omitted. | Trimmed and validated as HTTP(S). Do not embed credentials. |
| `ADAPTORCH_MCP_PROVIDER` | Model provider name, or `auto`. | Set with `ADAPTORCH_MCP_PROVIDER_MODEL`. `auto` uses the one provider whose own key variable is set (`OPENAI_API_KEY`, `ANTHROPIC_API_KEY`, `GROQ_API_KEY`, `OPENROUTER_API_KEY`, `GOOGLE_API_KEY`, `XAI_API_KEY`, `OPENCODE_GO_API_KEY`, `OPENAI_CODEX_API_KEY`, `WORKBUDDY_API_KEY`, `DEEPSEEK_API_KEY`, `COMMANDCODE_API_KEY`) and fails closed otherwise. |
| `ADAPTORCH_MCP_PROVIDER_MODEL` | Exact model ID. | Set with `ADAPTORCH_MCP_PROVIDER`. |
| `ADAPTORCH_MCP_PROVIDER_API_KEY` | Provider key or OAuth access token. | Required when `ADAPTORCH_MCP_PROVIDER` names a provider, unless you use the key command. Leave it unset with `auto`. |
| `ADAPTORCH_MCP_PROVIDER_API_KEY_COMMAND` | Your own helper that prints the key. | Mutually exclusive with the static key. Runs once, when the server starts. Restart the server to pick up a new key. |
| `ADAPTORCH_MCP_PROVIDER_AUTH_TYPE` | `api_key` or `oauth`. | OAuth currently supports explicit `openai_codex`. |
| `ADAPTORCH_MCP_PROVIDER_ACCOUNT_ID` | OAuth account ID. | Validated, hidden from errors, sent only with calls that need a model. |
| `ADAPTORCH_MCP_HTTP_AUTH_TOKEN` | Bearer token that clients use for a local HTTP server. | Keep it separate from your service key. |
| `ADAPTORCH_MCP_TIMEOUT_SECONDS` | Timeout towards the service for an embedded ASGI app. | The `adaptorch-mcp` command ignores it. Use `--timeout-seconds` there. |

The local HTTP server has fixed limits: request bodies up to 1 MiB, 300 seconds per request, and 503 once 128 connections are open. It has no SSE stream and does not check the `Origin` header.

**OAuth.** `openai_codex` accepts an OAuth access token that you own, with `ADAPTORCH_MCP_PROVIDER_AUTH_TYPE=oauth` and `ADAPTORCH_MCP_PROVIDER_ACCOUNT_ID=<your-account-id>`. Login and refresh stay on your side. Never send refresh tokens, cookies or a whole auth file.

More in [configuration](docs/configuration.md).

</details>

<details>
<summary><strong>Commands and diagnostics</strong></summary>

| Command | Purpose | Important options |
| --- | --- | --- |
| `adaptorch-mcp` | Start the stdio or HTTP MCP server. | `--transport {stdio,http}`, `--base-url`, `--api-token`, `--timeout-seconds`, `--stdio-framing`, `--http-host`, `--http-port`, `--http-auth-token` |
| `adaptorch-mcp-doctor` | Print local diagnostics with secrets removed. | `--json`, `--strict` |
| `adaptorch-mcp-smoke` | Check stdio `initialize` and `tools/list`. Needs a service key. | `--command`, `--base-url`, `--api-token`, `--timeout-seconds`, repeatable `--expected-tool` |

`adaptorch-mcp` takes the service URL from `--base-url`, then from `ADAPTORCH_CONTROL_PLANE_BASE_URL`, then falls back to `https://adaptorch.com`.

Without a key, a successful `tools/list` only proves that the server starts. With a key the list comes from the service, so it also proves that the key was accepted. Neither proves that a model can run.

The local HTTP server needs an extra: `pip install "adaptorch-mcp[http]"`. See [transports](docs/transports.md) for stdio over SSH, a local HTTP server and network behavior.

</details>

<details>
<summary><strong>Run options</strong></summary>

Ask `adaptorch_capabilities` which values the service accepts before you set `synthesis_mode` or `output_extractor`. The [tool reference](docs/tools.md) explains the main options. Your client shows every field in the tool's schema.

`prefer_ensemble_singleton` applies to a task with a single step. `true` asks the service to have several models answer it and combine the answers. `false` turns that off. `null` or no value leaves the choice to the service.

`adaptorch_get_run` with `include_output=true` reports provider token limits (`limit_observed`, `stop_observed` or `unknown`) separately from text that was clipped for display.

The engine's own benchmark and operator controls are in [run controls](docs/run-controls.md).

</details>

<details>
<summary><strong>GraphRAG dashboard graph</strong></summary>

The 0.6.6 clients share one hosted tool. Get the tenant and workspace from the [GraphRAG dashboard](https://adaptorch.com/app/graphrag-poc). Send only approved, de-identified text. The result includes all submitted source text.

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

- In this repository: [Claude Code plugin](docs/claude-code-b2c.md), [GitHub Action](docs/github-action.md), [client config examples](examples/)
- Setup: [Claude Code](https://adaptorch.com/integrations/claude-code/), [Cursor](https://adaptorch.com/integrations/cursor/), [Codex](https://adaptorch.com/integrations/codex/), [all clients and versions](https://adaptorch.com/clients/)
- Reviewing agent code: [Verify AI-generated code](https://adaptorch.com/verify-ai-generated-code/), [Check a patch](https://adaptorch.com/ai-generated-patch-verification/), [Compare review tools](https://adaptorch.com/compare/ai-pr-review-tools/)
- For agents: [llms.txt](https://adaptorch.com/llms.txt)
- On Glama: the [local client](https://glama.ai/mcp/servers/dmae97/Adaptorch-MCP) with every tool's input schema, and the [hosted endpoint](https://glama.ai/mcp/connectors/io.github.dmae97/adaptorch-mcp) with its health checks. Its license grade is F because the packages are proprietary.
- For maintainers: [development](docs/development.md), [service boundary](docs/remote-service-distribution.md), [publishing](docs/publishing.md), [changelog](CHANGELOG.md)

</details>

## Help

Run `uvx --python 3.12 --from "adaptorch-mcp>=0.6.6,<0.7" adaptorch-mcp-doctor --json`, check that the output shows no secrets or private paths, and [open an issue](https://github.com/dmae97/Adaptorch-MCP/issues) with it. Report security problems as described in [SECURITY.md](SECURITY.md).

## License

Proprietary. Copyright ClassicMate. All rights reserved. See [LICENSE](LICENSE).
