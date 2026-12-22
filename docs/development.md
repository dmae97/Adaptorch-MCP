# Development

Moved from the README on 22 December 2026. The text is unchanged apart from headings.

## Versions in this checkout

The SDK (`adaptorch-client`), terminal client (`adaptorch-cli`) and MCP adapter
(`adaptorch-mcp`) share version **0.6.5 in this checkout**. Each adapter pins
the matching SDK. Install all three together from this checkout with Python
3.11 or 3.12 to check the versions locally, without API credentials.

```bash
python -m pip install ./packages/adaptorch-client ./packages/adaptorch-cli ./packages/adaptorch-mcp
adaptorchctl --version
adaptorch-mcp --version
python -c "import adaptorch_client as sdk; print(sdk.__version__)"
```

PyPI publication is separate. Check the [SDK](https://pypi.org/project/adaptorch-client/),
[CLI](https://pypi.org/project/adaptorch-cli/) and [MCP](https://pypi.org/project/adaptorch-mcp/)
release pages for published versions. Upgrade the three packages in one command
to avoid retaining a previous SDK pin. The private engine and GitHub Action
follow their own release schedules.

**Source update (2026-09-08, not a publication):** this checkout adds request-scoped
SDK BYOK, bounded read-only polling, subject-bound responses and typed algorithm
observations. The local MCP facade uses a one-attempt, redirect-free transport and
preserves requested/selected modes without exposing private diagnostics. See the
[client contract and verification record](2026-09-08-algorithm-client-contract.md).

## Packages

| Path | Package | Purpose |
| --- | --- | --- |
| `packages/adaptorch-mcp` | `adaptorch-mcp` | Python CLI wrapper around `adaptorch.mcp_server` |

The wrapper intentionally delegates runtime behavior to `adaptorch.mcp_server`. That keeps MCP tools, resources, prompts, safety checks, and transports aligned with the latest AdaptOrch core release.

## Local development

```bash
git clone git@github.com:dmae97/Adaptorch-MCP.git
git clone git@github.com:dmae97/adaptorch.git  # alongside Adaptorch-MCP
cd Adaptorch-MCP
uv sync --all-packages --extra dev
uv run adaptorch-mcp --help
```

`uv.lock` pins the engine to the published `adaptorch` git revision. To validate the
wrapper against a local engine checkout (algorithm-parity and MCP BYOK runs), install it over the pin:

```bash
make engine-local ENGINE_PATH=../adaptorch
make check
```

`packages/adaptorch-mcp/tests/test_engine_algorithm_parity.py` fails closed when the exposed
synthesis modes, deprecated aliases, topologies, or output extractors drift from the engine.

## Branding assets

- GitHub hero: `assets/readme-hero.png`
- GitHub flow diagram: `assets/mcp-flow.png`
- GPT-image-2.0 raster prompt brief: `docs/brand/gpt-image-2-brief.md`

## Public release checklist

Run the public wheel gate for every distribution. It checks the client versions
and rejects wheels containing private engine code or dependencies.

For local validation only:

```bash
uv run ruff check packages/adaptorch-mcp
uv run mypy packages/adaptorch-mcp/src
uv run pytest packages/adaptorch-mcp/tests -q
uv run python -m build packages/adaptorch-mcp --outdir dist
```

Publishing requires an independently passing public-wheel gate and explicit release
approval. Only then follow `docs/publishing.md` for the applicable public package.
