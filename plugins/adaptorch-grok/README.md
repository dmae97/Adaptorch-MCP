# AdaptOrch plugin for Grok Build in the terminal

For the desktop app (formerly Cursor), use [the other plugin](../adaptorch-cursor/README.md).

This plugin supplies an AdaptOrch skill and configures the published remote MCP client.
It does not ship the private engine. Install and credential instructions, including the
separate Grok Bot review process, are in
[agent platform integrations](../../docs/agent-platform-integrations.md).

```bash
grok plugin marketplace add dmae97/Adaptorch-MCP
grok plugin install adaptorch --trust
```

The service key and model-provider settings are taken from the environment of the Grok
process. A model run can consume plan quota and separately billed provider tokens. Review
the plugin before granting trust and do not send secrets in chat or task content.

## Requirements, network and credentials

- Install [uv](https://docs.astral.sh/uv/) so that `uvx` is on your `PATH`. On the first
  start it downloads the pinned `adaptorch-mcp` client and its dependency
  `adaptorch-client` from PyPI, and Python 3.12 if you don't have it.
- Tool calls go over HTTPS to `https://adaptorch.com`. A submitted task goes to AdaptOrch
  and to the model provider that the run uses. That is the provider you configured. If you
  configured none, it can be the hosted provider named on the
  [trust page](https://adaptorch.com/trust).
- `ADAPTORCH_CONTROL_PLANE_TOKEN` holds your AdaptOrch service key. Every tool call needs it.
- `ADAPTORCH_MCP_PROVIDER`, `ADAPTORCH_MCP_PROVIDER_MODEL` and
  `ADAPTORCH_MCP_PROVIDER_API_KEY` are for runs that call your own model provider. Set all
  three or none. The provider key is sent only with calls that need a model.
- The plugin has no hooks and writes nothing to your project.

## License

Proprietary. Copyright (c) 2026 ClassicMate. All rights reserved. See [LICENSE](LICENSE).
