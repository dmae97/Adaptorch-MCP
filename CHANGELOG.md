# Changelog — adaptorch-mcp

All notable changes to the AdaptOrch MCP wrapper are documented here. The wrapper
delegates runtime behavior to the canonical `adaptorch` engine, so engine-level
accuracy work is surfaced here as activation/configuration, not duplicated logic.

## [adaptorch-client 0.6.7, adaptorch-cli 0.6.7, adaptorch-mcp 0.6.7, adaptorch 0.6.7] - 2026-12-27

- Harden MCP stdio/HTTP framing with strict JSON decoding (byte budget, nesting depth <= 64, finite floats, unique keys), clean EOF handling on `content-length` streams, duplicate `Content-Length` rejection, oversized newline draining, and HTTP `400` responses for negative `Content-Length`.
- Add shared `finite_number()` checks catching `OverflowError` on huge integers and rejecting booleans and non-finite floats across response projection and schema validation; require exact `int` values in `status_counts`.
- Write CLI configuration atomically with `tempfile.mkstemp`, `0600` permissions, `fsync`, and `os.replace` under a `0700` directory.
- Guard `keepalive` socket return so closed or unbacked connections are not placed back into the idle pool.
- Tighten the public wheel and sdist gate against exact `./` stripping, hidden dot-segments inside archive paths, wheel path traversal, and module-level engine imports inside control-flow blocks (skipping `if TYPE_CHECKING:`).
- Accelerate `adaptorch-client` JSON nesting depth scanning using a 64 KiB streaming byte-contraction pipeline while preserving the exact unclamped signed-depth contract.

## [adaptorch-client 0.6.6, adaptorch-cli 0.6.6, adaptorch-mcp 0.6.6, adaptorch 0.6.6] — 2026-12-27

- Align `adaptorch-client`, `adaptorch-cli`, `adaptorch-mcp`, and the code-free
  `adaptorch` meta-package on 0.6.6, refresh `remote_tool_catalog.json`, and
  advance the maintainer engine pin to `89383fb29`.
- Keep `topology_basis` in run, get, cancel and list results. It says whether a
  topology ran or was only planned. The wrapper dropped it, so a plan read like a
  topology that ran.
- Ship the LICENSE in every plugin folder and name ClassicMate in each skill,
  plugin README and Cursor manifest. The terms do not change.
- Rewrite the README around connecting, the tool list and what a result means.
  Benchmarks, transports, run controls and development notes moved to `docs/`.
- Correct the docs against the published 0.6.5 package: the stdio client stops
  waiting after 10 seconds by default, the key command runs once at start, the
  HTTP server needs the `http` extra and has fixed limits, and a fallback
  provider is refused.
- Pass `--timeout-seconds 130` in every shipped client config, so the client
  outlasts the 120 seconds that `adaptorch_run` waits by default.
- Remove the guide that used a Claude subscription token. Use a provider API key.
- Stop repeating plan prices, run limits and trial days in the docs, plugins and
  the offline tool catalog. They had drifted from the live plan catalog. The
  docs now point to `https://adaptorch.com/v1/plans`.
- Remove README instructions for `adaptorch audit`, which no public package
  includes.

## [adaptorch-client 0.6.5, adaptorch-cli 0.6.5, adaptorch-mcp 0.6.5] — 2026-12-20

- Build a dashboard-compatible evidence graph with the SDK, CLI or MCP. The
  hosted service receives the approved pack. Results include original sources
  and are checked against the request before being returned or written.

- Align the CLI, MCP, Python SDK and code-free bundle on 0.6.5. Both adapters
  pin the matching SDK. Upgrade them together in a shared environment.
- Add credential-free `--version` commands and `adaptorch_client.__version__`.
  Check the release set before building public wheels. Keep plugins on a
  published wheel until its replacement is available.
- Document read-only pull request checks using the pinned GitHub Action.

## [adaptorch-client 0.1.8, adaptorch-cli 0.1.8, adaptorch-mcp 0.6.4] — 2026-12-16

### Added — engine parity (`bottleneck_coupling`, host-LLM orchestration, trial usage, protocol 2025-11-25)

- Project `bottleneck_coupling` in `adaptorch_route_topology` features across both
  `adaptorch-client` (`TopologyAdvice`) and `adaptorch-mcp` (`output_schema`), fixing
  fail-closed rejection of routing responses from updated engines.
- Accept `pesco.lite.initial-routing/v1` routing advice schemas and optional bounded
  `budget_preflight` cost-downshift recommendations in `adaptorch-client`
  (`orchestration_value`) and `adaptorch-mcp`.
- Wire service-advertised zero-BYOK `adaptorch_host_orchestrate` (`plan` and
  `synthesize`) and resource `adaptorch://host-protocol` with closed argument validation,
  strict claim-boundary projection (`zero_byok: true`, `is_correctness_proof: false`),
  and zero provider-credential forwarding.
- Preserve MCP protocol version `2025-11-25`, bounded `initialize.instructions`,
  `adaptorch_capabilities` host-orchestration fields (`byok_supported`,
  `host_llm_kernel`, `server_capabilities.host_orchestration_enabled`), and optional
  `adaptorch_usage` trial counters (`trial_used`, `trial_limit`, `trial_remaining`,
  `trial_model`).
- Forward `X-MCP-Client-Name` (sanitized from `initialize.params.clientInfo.name`) and
  `X-Request-ID` headers on thin-remote `/v1/mcp` requests.
- Reconcile hosted plan catalog documentation and offline discovery descriptions to
  Plus `$29`/mo (150 runs), Pro `$59`/mo (350 runs), Team `$149`/mo (1,000 runs) with a
  3-day free trial, remove stale `ensemble_members` from offline `adaptorch_run` schema,
  and bump plugin pins to `adaptorch-mcp==0.6.4`.

## [adaptorch-mcp 0.6.3] — 2026-11-27

### Added — engine algorithm wiring (`run-output.v1`, `run-generation.v1`, claim recheck, catalog parity)

- Wire closed-schema projection and advertised `outputSchema` for optional
  `adaptorch_get_run(..., include_output=True)` responses (`run-output.v1`), including
  `run-generation.v1` bounded generation observations (`limit_observed`, `stop_observed`,
  `unknown`), per-subtask display clipping fields (`display_truncated`, `returned_bytes`),
  and model-reported `thought` with strict `is_evidence: false` enforcement. Malformed
  optional `output` payloads drop to `null` without losing the run summary.
- Wire opt-in `adaptorch_recheck_claim` forwarding when advertised by the authenticated
  control plane, with closed argument validation (`claim`, `quotes`), submission-only BYOK
  header forwarding, and closed receipt projection (`verdict`, `elapsed_ms`,
  `input_tokens`, `output_tokens`). Offline discovery remains unchanged at nine core tools
  plus authenticated routing.
- Project `annual_price_usd` and `trial_days` in `adaptorch_plan_catalog` /
  `adaptorch_capabilities` / `adaptorch://plans/cloud` while preserving backwards
  compatibility with older catalog responses.
- Sync offline discovery catalog (`remote_tool_catalog.json`) and Cursor/Grok/Kimi plugin
  pins to `adaptorch-mcp==0.6.3`.

### Documentation & SEO

- Add measured `gpt-6-luna` 3-arm math benchmark comparison (`OFF` vs `VOTE x3` vs `ON`,
  n=351 paired units) and Three.js 9-scene `OFF` vs `ON` render comparison tables with full
  methodology and claim boundaries to root and package READMEs.
- Upgrade GitHub/PyPI metadata, keywords, classifiers, heading hierarchy, and answer-first
  FAQ sections for search and AI-answer discoverability.

## [adaptorch-client 0.1.7, adaptorch-cli 0.1.7, adaptorch-mcp 0.6.2] — 2026-11-15

Published to PyPI from tags `adaptorch-client-v0.1.7`, `adaptorch-cli-v0.1.7` and
`adaptorch-mcp-v0.6.2` on `c22d418`. CLI and MCP require client 0.1.7.

### Added — authenticated routing advice

- Add `adaptorchctl route`, `AdaptOrchClient.route_topology` and optional thin MCP
  routing through the same authenticated hosted endpoint. Public packages remain
  remote-only and never ship or import the private engine.
- Validate bounded DAG input and non-authorizing PESCO evidence. Reuse the SDK's
  typed cost-advice projection instead of duplicating it in the MCP wrapper.
- Return a bounded protocol error for missing, malformed or mismatched discovery
  resources instead of propagating decoding or filesystem exceptions.
- See [routing scope and security limits](docs/pesco-routing.md).

### Added — opt-in audit transport (adaptorch-mcp)

- Preserve service-advertised `adaptorch_audit`, `adaptorch_get_audit` and
  `adaptorch_get_audit_artifact` with pinned closed input/output DTO schemas,
  bounded response validation, audit-ID binding and matching structured content.
  Offline discovery remains unchanged. Audit tools never forward provider
  credentials and the wrapper runs no reviewer. The tools appear only when the
  hosted service advertises them. See [audit transport contract](docs/audit-transport.md).

### Unchanged

- The 0.6.1/0.1.6 smoke default URL and CLI BYOK-help fixes are kept as released.

## [Agent platform integrations] — Unreleased

### Added

- A Kimi Code plugin manifest, a Grok Build plugin and marketplace, and a shared usage
  skill, all using the published remote-only client. The existing Cursor plugin is
  documented as the Grok Bot marketplace submission candidate.
- Setup, credential handling, data transfer and platform-specific publication steps.

### Changed

- The Claude Code plugin exposes provider, model and sensitive provider key options for
  model-backed runs, in addition to the AdaptOrch service key.

## [adaptorch-mcp 0.6.1, adaptorch-cli 0.1.6] — 2026-11-03

### Fixed

- `adaptorch-mcp-smoke` defaults to `https://adaptorch.com`, the same hosted fallback as
  `adaptorch-mcp`, instead of `http://127.0.0.1:8000`, and waits up to 30 seconds
  instead of 10. Run without `--base-url`, it used to time out against a local port
  nothing listens on. Pass `--base-url http://127.0.0.1:8000` for a local control plane.
- `adaptorchctl run submit --help` now says how to send your own provider key (BYOK):
  `ADAPTORCH_PROVIDER`, `ADAPTORCH_PROVIDER_MODEL`, `ADAPTORCH_PROVIDER_API_KEY`, or
  `config set provider.*`. The behavior already existed in 0.1.5; keys still never go
  on the command line.

### Notes

- adaptorch.com did not route `POST /v1/mcp`, the path every 0.6.x call is forwarded to,
  until 2026-11-03, so 0.6.0 answered every call with "Remote MCP request failed". That
  was a server-side fix; 0.6.0 works against adaptorch.com now.

## [GitHub Action] — Unreleased

### Added

- Root composite action for remote task submission, bounded status observation,
  optional evidence verification gating, JSON report download, and read-only recovery.
- The action reuses the public SDK at its pinned action ref. Provider credentials are
  submission-only, and a submission is not automatically retried on a lost response.
- Local HTTP integration tests and a GitHub Actions workflow exercise the action
  without hosted credentials or private engine dependencies.

## [Claude Code plugin 0.1.0] — Unreleased

### Added — `adaptorch` plugin and marketplace

- `plugins/adaptorch`: a Claude Code plugin that runs the published `adaptorch-mcp`
  0.6.x client over stdio in the `remote` profile and adds a public `adaptorch` skill.
  The API key is a `sensitive` plugin option, so Claude Code keeps it in its secure
  store and passes it only to the MCP server's environment. Without a key the tools
  list and calls return a setup error.
- `.claude-plugin/marketplace.json` makes this repository a marketplace:
  `claude plugin marketplace add dmae97/Adaptorch-MCP`, then
  `claude plugin install adaptorch@adaptorch`.
- `test_claude_plugin.py` pins the plugin to the remote tool set, the current
  `adaptorch-mcp` version range and a sensitive token, and keeps internal-only terms
  out of the public skill.

## [adaptorch-mcp 0.6.0] — 2026-10-30

### Added — optional candidate verification

- Accept the service-advertised `adaptorch_verify_candidate` and
  `adaptorch_get_verification_report` tools without a private engine dependency.
  Verification never forwards BYOK credentials. Reports use a closed projection,
  bind candidate/revision/verifier/environment identities, and preserve failure,
  timeout and unknown states. No generation, correctness proof or release approval
  is implied. Local OMK native MCP acceptance passed; deployment and publication
  remain separate.

### Changed — remote-only public client

- `adaptorch-mcp` no longer requires the private `adaptorch` engine at runtime. The public CLI, stdio and loopback HTTP paths forward a restricted JSON-RPC MCP surface to the configured hosted service through `adaptorch-client`.
- Added bounded stdio framing, authenticated HTTP request handling, upstream response identity checks, remote tool projection and run-scoped BYOK forwarding. HTTP serving remains opt-in through the `http` extra.
- Moved the in-process engine bridge (`hardening`, `runtime`, `control_plane_backend`, `backend_config`) out of the wheel into the unpublished `adaptorch_mcp_legacy` package under `packages/adaptorch-mcp/legacy`. Code importing `adaptorch_mcp.hardening` or `adaptorch_mcp.runtime` must move to the remote client or the maintainer bridge.
- Removed the `engine-dev` extra. The engine is a maintainer-only `engine` dependency group of the unpublished workspace root; test modules that need it are skipped at collection when it is absent (`packages/adaptorch-mcp/tests/conftest.py`), replacing the hand-kept Makefile ignore and deselect lists.
- `adaptorch-mcp-doctor` reports `ok` from `adaptorch-client`, not the engine; the engine is listed only as an optional parity probe.
- `scripts/check_public_wheels.py` also fails a wheel that imports the private engine at module level, and CI now gates `adaptorch-mcp`.
- Platform connector registration and hosted deployment are not included.

### Added — credential-free stdio introspection

- Without `ADAPTORCH_CONTROL_PLANE_TOKEN`, stdio now starts and answers `initialize`, `ping` and `tools/list` from a pinned catalog (`remote_tool_catalog.json`, projected from hosted engine `fe286c7e6`). `tools/call` and `resources/read` return `-32001` and make no network request. HTTP serving still requires the token; the hosted `/mcp` endpoint is unchanged. With a token configured, tools are listed live as before.
- Added a root `Dockerfile` that installs the client and wrapper from one pinned public commit, for local reproduction of registry checks. Glama builds from its admin build spec instead; `docs/glama.md` records the values, and `glama.json` names the maintainer.
- `make test` runs on the public install alone; engine-bound tests are skipped at collection.

## [adaptorch-client 0.1.6] — 2026-10-30

### Fixed — BYOK through the remote MCP client

- `RequestSpec` accepts a provider credential for `POST /v1/mcp` as well as
  `POST /v1/runs`; any other method or path still raises `ValueError`. With 0.1.5,
  `adaptorch-mcp` 0.6.0 failed every `adaptorch_run` call that carried a BYOK
  credential. `adaptorch-mcp` now requires `adaptorch-client>=0.1.6`.
- `scripts/test_installed_wheel.sh` installs a built wheel with its workspace
  dependencies at the declared floor and runs the package tests against it. CI runs
  it for every package; `publish.yml` runs it against PyPI alone, so a package cannot
  be released before the floor it requires.

## [adaptorch-client 0.1.5 / adaptorch-cli 0.1.5] — 2026-10-26

### Changed — persistent connections

- `adaptorch_client.keepalive` adds urllib handlers that keep HTTP/1.1 connections
  alive. Reads (`GET`/`HEAD`) reuse an idle connection for up to 4 s while its socket
  shows no EOF; at most four idle connections are kept per origin. `POST`/`PUT` always
  open a fresh connection and are sent once. A read whose reused connection the server
  had already closed is written once more on a fresh connection; a timeout is never
  re-sent. The handlers keep the stock `http_open`/`https_open` entry points, so the
  opener still has no redirect, proxy or retry handler.
- The TLS context (system trust store, hostname verification, TLS 1.2 minimum) is built
  once per client on first HTTPS use instead of once per request, which loaded the CA
  store every time.
- On Linux the client sets `TCP_QUICKACK` before each response, so a server that
  leaves Nagle on cannot hold a reused connection on the 40 ms delayed-ACK timer.
  Loopback HTTPS reads measured 4.1-5.6 ms with a connection per request and
  0.4-0.6 ms with reuse (100 sequential reads).
- `AdaptOrchClient.close()` and context-manager support release pooled connections.

### Changed — parsing cost

- The 64-level JSON nesting bound now strips strings with a possessive, non-backtracking
  regular expression and sums brackets in C. A 20,000-input fuzz test pins it to the
  previous per-character scanner, including unterminated strings and escapes.
- `stored_copy` copies decoded JSON (dicts, lists, scalars) directly and keeps `deepcopy`
  for anything else. `RunListResponse.from_payload` on a 3 MB, 5,000-run page fell from
  268 ms to 129 ms; `to_payload` from 63 ms to 25 ms.

### Added — evidence verdict

- `EvidenceReport.execution_status`, `verification_status` and `verification_source`
  type the engine's split between run execution and verification (`9549892d`, served
  at `a490658c`). `PASSED` requires every verifier check to pass; a lone run-level check
  leaves the verdict `NOT_RUN`. Older servers leave the fields `None`, unknown values
  are preserved, and non-string values are contract errors.

### Added — saved run reports

- `AdaptOrchClient.get_run_report(run_id, *, format="json", locale=None)` downloads
  the hosted `GET /v1/runs/{run_id}/report.{json|pdf}` and returns a `RunReport` with
  the served bytes unchanged, their `sha256`, and the JSON `snapshot_sha256`. The
  report includes the saved, redacted final LLM answer (`io.output`); the engine PDF
  shows it as readable text. A JSON report must belong to `run_id`; a PDF must carry
  `application/pdf` and a `%PDF-` signature. `locale` is PDF only. Report downloads
  use a separate 32 MiB response bound; other responses keep 8 MiB.
- `adaptorchctl run report RUN_ID [--format json|pdf] [--locale en|ko|zh-CN] --out FILE`
  writes a new file only (never overwrites) and prints a summary without content.
- The public OpenAPI contract documents `GET /v1/runs/{run_id}/report.{format}`.

### Fixed — CLI

- `adaptorchctl run wait` defaulted to a fixed 100-read cap, so the documented
  `--timeout 300 --interval 2` stopped with `poll_limit` after about 200 s. The read
  budget now defaults to `ceil(timeout / interval) + 1`, and `--max-polls N` sets an
  explicit cap. One existing test that encoded the 100-read cut-off now expects the
  deadline.
- Output piped into a reader that exits early no longer ends in a `BrokenPipeError`
  traceback with exit code 1; the exit code still reports the command.
- A failure with no HTTP response prints `no HTTP response: network, TLS or timeout`
  instead of `HTTP None`.
- The CLI requires `adaptorch-client>=0.1.5,<0.2`.

## [adaptorch-client 0.1.4 / adaptorch-cli 0.1.4] — 2026-10-25

- `AdaptOrchClient.navigate_evidence(question, evidence_pack, *, algorithm_version=
  "graph_v5")` calls the hosted `POST /v1/navigation/evidence` (engine `ba3b7d840`)
  and returns a typed `EvidenceNavigation`. `NAVIGATION_ALGORITHMS` lists the accepted
  versions; unknown values fail before any request. The result fails closed unless
  `evaluation.semantic_support` is `NOT_EVALUATED`.
- `adaptorchctl navigate --question ... --evidence-pack FILE [--algorithm ...]` wraps
  it. The CLI now requires `adaptorch-client>=0.1.4,<0.2`.
- A wrapper parity test pins `NAVIGATION_ALGORITHMS` to the engine's
  `NavigationAlgorithm`.

## [adaptorch-client 0.1.3 / adaptorch-cli 0.1.3] — 2026-10-09 (release candidate)

- Preserve optional `verification.diagnostics/v1` observations in typed SDK
  Run/EvidenceReport and CLI JSON. Closed codes, provenance, scope and four PDF
  tool names survive; malformed or unknown-version metadata is omitted without
  discarding the run result. Project reports remain untrusted observations.
- Existing verdicts, receipts and CLI failed/cancelled/inconclusive exit codes
  8/9/10 are preserved. The CLI now requires `adaptorch-client>=0.1.3,<0.2`.
- Pin workspace validation to engine `b19124b0d26be7812fc875fe21c223bb335634fa`,
  confirmed on the hosted control plane by the 2026-10-09 post-deploy build and
  public-contract checks. The engine package version remains 0.1.2.
- The source MCP projection follows the same diagnostic contract. MCP stays at
  0.5.2; its public wheel gate and separate migration/release remain unchanged.

## [Unreleased]

### Changed — engine pin follows the served `a490658c` (2026-10-26)

- The workspace engine pin moves from `0e265003f` to `a490658ce`, the latest public
  build identity the engine's own runbook records for `https://adaptorch.com`
  (`/.well-known/adaptorch-build.json`, observed 2026-10-26). This session could not
  reach that endpoint through its network proxy, so the pin rests on that record. The
  next eight engine commits change billing, marketing and frontend code only.
- The pinned engine adds the hosted `POST /v1/navigation/evidence` route the 0.1.4 SDK
  calls, the evidence execution/verification split, verification-provenance gating for
  router and bandit learning, and an opt-in `/v2` evidence basis route. New hosted-wiring
  tests read the verdict and the navigation route from the real engine app.
- The full suite passes unchanged on the new pin under Python 3.11 and 3.12.

### Changed — MCP transports

- `SafeControlPlaneConnector` builds one keep-alive opener per connector from
  `adaptorch_client.keepalive`, so `adaptorch_run` polling reuses a connection.
  `adaptorch-mcp` now declares `adaptorch-client>=0.1.5,<0.2`. Submission and
  cancellation stay single-attempt on fresh connections. The urllib handler seams the
  wire tests patch are unchanged.
- The loopback HTTP listener caps concurrency at `ADAPTORCH_MCP_MAX_SSE_SUBSCRIBERS`
  plus 64 (503 beyond it), bounds graceful shutdown to 10 s and omits the `server`
  header.
- `within_json_depth` shares the client's C-backed nesting scan.

### Fixed — stdio smoke and SSH

- `adaptorch-mcp-smoke` read responses through a buffered text reader while waiting on
  the pipe with `select`. When both answers arrived in one read and the process kept
  stdout open, as an SSH session can, the smoke timed out despite holding both. It now
  splits lines from the descriptor itself, caps a line at 8 MiB, reports non-JSON
  stdout with an `ssh -T` hint without echoing the line, and reports a server that
  closes stdin early.
- READMEs document stdio over SSH, the transport matrix, and that no UDP transport
  exists (MCP defines stdio and Streamable HTTP; every AdaptOrch API is HTTP over TCP).

### Tests

- The client test server stops polling within 50 ms instead of 500 ms and treats a
  peer reset like a broken pipe, which removed a stray server traceback. The SDK suite
  dropped from 76 s to 13 s; the workspace suite from 94 s to 41 s.

### Changed — engine pin follows graph_v5 navigation (2026-10-25)

- The workspace engine pin moves from `b19124b0d` to `0e265003f`, the revision the
  hosted control plane serves (`/.well-known/adaptorch-build.json`, post-deploy verify
  green). That engine makes `graph_v5` the default for its read-only navigation
  surfaces and adds `algorithm_version` to `adaptorch_navigate_evidence`.
- The remote profile still exposes nine tools: `adaptorch_navigate_evidence` stays
  `full`-profile only, like the local router. New parity tests assert both that the
  remote profile withholds it and that its `algorithm_version` enum and default derive
  from the engine's `NavigationAlgorithm`.
- No package version changes. The public `adaptorch`, `adaptorch-client` and
  `adaptorch-cli` wheels carry no navigation code, and `adaptorch-mcp` stays
  unpublishable while it depends on the private engine.

### Changed — engine pin follows the served control plane

- The CI engine pin moves from `5b22381` to `7bd2aa7`, the revision the hosted
  control plane reports in `/.well-known/adaptorch-build.json` (checked
  2026-10-08; previous pins included `c89d62c`, `7b4b021`, and `8152b13`). Wrapper
  tests now run against the engine that serves `https://adaptorch.com/mcp`.
- Since `8152b13`, the engine adds OFF-by-default GraphRAG transport/storage
  support and derives its default MCP server version from the installed engine
  release. The hosted engine now reports `0.1.2`; this wrapper continues to pass
  its own package version explicitly.
- Auto-provider documentation now includes the engine's `DEEPSEEK_API_KEY` and
  `COMMANDCODE_API_KEY` variables, which this engine lists in
  `DEFAULT_API_KEY_ENV`. No credential resolution policy is changed.
- The pinned engine still answers malformed BYOK headers with HTTP 503. The
  HTTP 400 answer needs a later core deployment.

### Fixed — MCP server identity

- `initialize` and the `adaptorch://server-info` resource report this package's
  release as `serverInfo.version`. They reported the engine's fixed
  `MCPServerConfig` default `0.1.0`, so an `adaptorch-mcp` 0.5.2 install showed
  up as `v0.1.0` in MCP clients.

### Fixed — request rejection projection

- Remote HTTP 400/422 tool failures include a fixed validation remedy without
  forwarding upstream input or Pydantic context. Rejected envelopes retain
  `retryable` only when it is a boolean; omission stays omission for older engines.
- Malformed BYOK headers need a matching core update to answer HTTP 400; this
  wrapper change alone does not update a server. Until then the control plane
  answers them with HTTP 503.

### OAuth BYOK (source change)

- MCP process settings `ADAPTORCH_MCP_PROVIDER_AUTH_TYPE` and
  `ADAPTORCH_MCP_PROVIDER_ACCOUNT_ID` preserve request-scoped Codex OAuth
  metadata. A matching local engine is required; older engines fail closed.
- SDK `ProviderCredential` adds optional `auth_type` and `account_id`; both
  access tokens and account metadata are hidden from repr/error text and sent
  only on run submission. CLI reads the matching provider env/config fields
  without mixing an environment token with a stored account.
- The hardened transport forwards OAuth headers and redacts the actual submitted
  token snapshot without invoking a rotating credential command again.
- OAuth login/refresh remains client-owned. This is not a hosted OAuth login
  service, support for other providers or an RQ credential bridge.
- Released on PyPI as `adaptorch-client` 0.1.2 and `adaptorch-cli` 0.1.1
  (2026-09-30). The CLI now requires `adaptorch-client>=0.1.2`: its OAuth
  submission path passes `auth_type`/`account_id`, which 0.1.1 rejects with a
  `TypeError`. The MCP wrapper is not republished to PyPI; it depends on the
  private engine, which the public wheel gate refuses.

### Added

- The remote profile now projects the engine's duplicate-run surface instead of
  discarding it. `adaptorch_run` results carry `request_idempotency_key`,
  `collection_status`, `artifact_status`, `connector_recovery`, `recovery`,
  `consumer_receipt`, and the previously dropped `first_run_receipt`. Each object
  is projected through a closed allowlist: a malformed record drops that field
  rather than voiding the run summary, and a `consumer_receipt` that claims
  `correctness_guaranteed: true` is refused outright.
- Error envelopes carry the engine's recovery vocabulary: `reason`,
  `request_outcome`, `next_action`, `run_id`, `idempotency_key`, `attempts`,
  `retry_after_seconds`, and `message_ko`. `new_run_safe` may only ever be
  `false` — a response claiming a fresh submission is safe after an uncertain
  request is dropped as malformed.
- `adaptorchctl run wait <run_id> [--timeout S] [--interval S]`: the CLI form of
  the MCP `resume_run_id` contract. It polls an existing run to a terminal status
  and never submits another one.

### Fixed

- `resume_run_id` calls were not subject-bound. `sanitize_tool_response` read the
  expected run only from a `run_id` argument, so a resume response for a
  *different* run passed the binding check. It now falls back to `resume_run_id`.
- A 4xx refusal lost its remediation. `SafeControlPlaneConnector` owns its own
  one-attempt transport, so it never produced the recovery record the engine's
  error payload reads, and a keyless caller saw only "401" instead of the three
  `X-Provider*` headers to send. The transport now emits that record, with the
  status classification derived from the engine's `caller_fixable_status()`
  rather than a re-listed literal.
- A transport failure carries no HTTP status; the availability projector
  required an integer and replaced the whole envelope with "unsupported tool
  response format". `status_code: null` is now accepted.
- `_finite_float` called `float()` unguarded in the JSON `parse_float` hook.

### Billing wiring (tests and docs only, no source change)

- A spent plan quota was never actionable through this wrapper against the hosted control
  plane. Its 429 carried only `{"detail": "..."}`, so the parent's `_quota_exceeded_usage`
  returned nothing and callers saw `CONTROL_PLANE_REJECTED` with no usage. The control plane now
  answers with the `QUOTA_EXCEEDED` body the connectors already parse (`quota_limit`,
  `quota_used`, `quota_remaining`, `plan_level`, `period`, and `upgrade_url` when a higher plan
  exists). The wrapper needed no change: it already projected that shape.
- `test_control_plane_backend.py` freezes the control plane's 429 body (`CONTROL_PLANE_QUOTA_429`)
  and drives it through the real one-attempt transport and the remote projection, so this seam
  cannot drift silently. The engine pins the same literal; change both or neither.
- `test_quota_response_contract.py` refuses seven hostile `upgrade_url` shapes (absolute URL,
  `//host`, backslash, `javascript:`, relative, control character, over-long). Behaviour was
  already fail-closed; it is now locked.
- The hosted `/mcp` endpoint's `adaptorch_usage` answered a different number than the REST
  `/v1/usage` this wrapper reads: it counted stored run records against the tenant's billing plan,
  while REST reports the counter admission charges at the key's own tier. The control plane now
  answers both from one implementation, so `plan_level`, `used`, `limit` and `remaining` agree
  whichever MCP surface a client uses.
- `docs/tools.md` documents the full usage envelope and the billing boundary: run API keys cannot
  manage billing, so the wrapper exposes no checkout or portal tool by design.
- A structured refusal needs a control plane that emits it. Older deployments keep answering the
  opaque 429, which is still projected as `CONTROL_PLANE_REJECTED`.

## [0.5.2] - 2026-09-20

### Changed

- Re-pinned the engine lock from `d1dfea841a` to `4ab017244`, so the wrapper
  ships the current published algorithm and control-plane contract. The pin
  carries the engine's `fix(mcp)` for control-plane 5xx reporting (status and
  retry info instead of an opaque `N8nHttpError`) and the billing/plan-catalog
  surface that now advertises `trial_days` for the paid plans.
- The advertised algorithm surface is unchanged: `paper`, `robust`,
  `robust_lite`, and `stable_hybrid` remain the executed synthesis modes and
  `fourier_aggressive` still resolves to `stable_hybrid`. Verified against the
  working-tree engine with `make engine-local` plus `test_engine_algorithm_parity.py`.

### Notes

- Patch release only: the same in-process wrapper over `adaptorch[api]>=0.1.2,<0.2`.
  No private-engine code, API client, or CLI distribution is published here.

## [Unreleased]

### Fixed — tri-state ensemble singleton hint

- The engine's `prefer_ensemble_singleton` is tri-state: `true` forces the
  ensemble preference on, `false` disables the auto preference explicitly, and
  `null`/omitted leaves the auto policy in charge. Docs described a boolean
  flag, and the parity gate only exercised `true`, so a wrapper that coerced the
  argument to a bool would have turned every omission into an opt-out without
  failing a test. `docs/tools.md`, `docs/configuration.md` and `README.md` now
  state all three values, and `test_engine_algorithm_parity.py` asserts the
  remote profile forwards each one distinctly and rejects a non-boolean.

### Added — tenant Auto model metadata

- Preserve the control plane's `model_selection_source` alongside the selected
  `model` in remote MCP results. On supporting control-plane deployments, model
  `auto` resolves tenant defaults/history; provider authentication remains required.

### Fixed — 2026-09-11 hosted wiring

- Add per-submission SDK `ProviderCredential` and CLI BYOK environment support;
  credentials are never attached to reads/cancellation or JSON request bodies.
- Accept the hosted `artifacts` map without inventing download URLs or file metadata.
- Preserve actionable FastAPI `detail` errors while redacting both authentication keys.
- Preserve requested/selected serving modes through the MCP response projection and
  distinguish serving-only `auto` from engine algorithms in parity tests.
- Test SDK, CLI and the MCP wrapper against actual local engine HTTP routes;
  include client/CLI in workspace and CI gates. No live model or account is used.

### Added (2026-09-10) — ModelStudio Token Plan connection

- Document request-scoped `modelstudio-maas` credentials for MCP and SDK clients
  talking to a control plane with the new provider. Client code keeps using its
  existing transport; no engine code or new dependency is copied into the SDK.
- Add an SDK/MCP → local control-plane → simulated provider HTTP test, skipped
  unless that engine exposes the provider. It is not in the current default
  auto-provider map; hosted deployment and automated-batch permission are not implied.

### Changed (2026-09-09) — verifier and VERA discovery

- `adaptorch_capabilities` projection now preserves engine-declared `verifier_types`,
  `verification_outcome_kinds`, `verification_decisions`, and `evidence_causalities`
  when present. Older engines that omit them still project; malformed lists fail closed.
  Listed values are discovery, not a correctness proof.

### Changed (2026-09-08) — MCP and SDK algorithm boundaries

- Preserve serving-only `auto`, requested/selected synthesis modes, and independent
  result/evaluation observations without inferring correctness or final execution.
- Add explicit request-scoped SDK BYOK, bounded GET polling and response run-ID
  checks. The SDK remains standard-library-only and never imports the private engine.
- Route the MCP facade through a one-attempt parent-compatible HTTP boundary:
  no redirects or ambient proxies, bounded strict JSON, run-only provider headers,
  and subject validation before collection. Engine task/routing logic is unchanged.
- Reject duplicate keys, non-finite numbers, malformed error flags and invalid
  observation types. Preserve validated quota counters with a fixed public error,
  not arbitrary operator text; error results do not claim successful structured output.
- Expose REST schema/build observations and preserve artifact reference maps separately
  from structured artifact IDs. Add source-path configuration for editor type checking.
- These are source changes, not a package publication or hosted inference-tape API.
  See [client contract and evidence](docs/2026-09-08-algorithm-client-contract.md).

### Security (2026-09-05)

- The proposed stricter wheel policy is held for a separate release decision:
  it conflicts with the published 0.5.1 in-process wrapper. This integration keeps
  the current gate, dependency cap and launcher, and does not publish a package.
- Earlier license grants are unaffected by future releases.

### Added

- `ADAPTORCH_MCP_PROVIDER=auto` picks the tenant's own provider key from the MCP
  process environment. Same rule as the engine's `ADAPTORCH_EXECUTION_PROVIDER=auto`
  (exactly one of `OPENAI_API_KEY`, `ANTHROPIC_API_KEY`, `GROQ_API_KEY`,
  `OPENROUTER_API_KEY`, `GOOGLE_API_KEY` present), applied to the tenant's machine
  instead of the operator's deployment, so a hosted control plane that refuses
  keyless runs (`401 byok_credentials_required`) works without copying a key into
  a second variable. `ADAPTORCH_MCP_PROVIDER_MODEL` is still required. Zero or
  more than one key, or `ADAPTORCH_MCP_PROVIDER_API_KEY` set alongside `auto`,
  fails closed with a message that names variables and never a value. The
  provider list is derived from `adaptorch.providers.DEFAULT_API_KEY_ENV`; a
  docs-truth test keeps the three places that spell it out from drifting.

- `adaptorch-mcp-doctor` (text mode only) ends with one pointer to the free hosted Starter plan when `ADAPTORCH_CONTROL_PLANE_TOKEN` is not set — the moment an operator is asking how to connect. The sentence and its plan facts are the engine's own `adaptorch.hosted_hint` (engine >= 0.1.3); an older engine prints nothing rather than a retyped number. `--json` output, exit codes, and a configured token are untouched; `ADAPTORCH_NO_HOSTED_HINT=1` silences it. The link carries `utm_source=pypi&utm_medium=mcp-doctor` and nothing else.

- Consumer run receipt on the remote surface. `adaptorch_get_run` now projects `first_run_receipt` and declares it in the advertised `outputSchema`, so an MCP client answers the buyer's question directly: `verdict` (`OK` / `DEGRADED` / `FAILED`), `budget_state` (`within_cap` … `cap_exceeded`), `verification_state` (`passed` / `failed` / `not_run` / `error`), and the beta `claims` block. `correctness_wall` remains the auditor's view; this is the consumer's.
- The receipt is built from the user's prompt and persisted beside a server artifact path and a keyed digest. The wrapper republishes four fields and drops everything else — `artifact_path`, `prompt_sha256`, `prompt_hmac_sha256`, and the redacted preview never reach a client, and the projection re-validates rather than trusting the parent to have stripped them.
- A receipt claiming `b2c_launch_ready`, `full50_claimed`, or `official_correctness_claimed` is projected as `null` instead of forwarded: a beta must not tell a paying consumer it is finished. A malformed receipt nulls the same way and leaves the run summary intact, so a client keeps status without receiving an unvalidated verdict.
- `packages/adaptorch-mcp/tests/test_first_run_receipt_output.py`: 40 cases covering every verdict/state value, the closed key set, overclaim rejection, malformed-claims rejection, `get_run` wiring, and agreement between the projection and the advertised schema.
- Parity coverage extended to the receipt: wrapper vocabulary must equal the installed engine's enums, the wrapper's claim defaults must equal `ClaimBoundary()`, engine-authored projections must survive the wrapper byte-for-byte, and `docs/tools.md` must declare the vocabulary.
- Orchestration cost advisory on the local planning surface. `adaptorch_route_topology` now returns an additive `orchestration_value` block projected through a closed schema: verdict, recommended action, cost/latency ratio against the `sequential` baseline, token and optional USD estimates, the caller's measured gain and acceptance bar, and a `claim_boundary`. It answers "is this orchestration worth paying for" before a run pays for it — and it is a disclosure, never a selector.
- The wrapper adds no thresholds and no accuracy claims. Replication topologies (`multi_model_ensemble`, `multi_turn_debate`) project as `replication_unproven` unless the caller supplies both `measured_quality_gain` and `min_quality_gain`; the engine owns that logic and the wrapper only republishes it.
- `adaptorch_route_topology` output is now projected at all. It previously fell through to "unsupported tool response format" in any sanitizing path; the projection bounds routing stages, reason length, and the feature key set, and rejects unknown feature keys so router internals cannot widen the surface.
- Engine-skew disclosure in `adaptorch-mcp-doctor` (diagnostics `v3`). The new `algorithmSurface` section reports `engineExportsOrchestrationValue`, `orchestrationValueParity` (`match` / `drift` / `unavailable`), and `driftingFields`. A published wrapper meeting an older engine reads `unavailable` and stays OK; a genuine vocabulary mismatch reads `drift` and fails the doctor closed, so a wrapper/engine pin gap is visible instead of silent.
- `packages/adaptorch-mcp/tests/test_orchestration_value_output.py`: 40 projection cases covering accepted shapes and every fail-closed rejection (unknown verdict, mutated claim boundary, non-finite ratio, out-of-range gain, a measured-flag that disagrees with the reported gain).
- Parity coverage extended: wrapper verdict/action/claim-boundary constants must equal the installed engine's, live engine advisories must survive projection byte-for-byte, `docs/tools.md` must declare the engine vocabulary, and the remote profile must still withhold the local router.
- Process-local MCP BYOK configuration via `ADAPTORCH_MCP_PROVIDER`, `ADAPTORCH_MCP_PROVIDER_MODEL`, and `ADAPTORCH_MCP_PROVIDER_API_KEY`. Provider credentials are forwarded only on run submission headers, never added to MCP tool arguments or JSON bodies, and provider keys are excluded from repr/error output and non-run requests.
- Core/wrapper regression coverage for environment validation, secret non-persistence, run-only header forwarding, error redaction, and fail-closed behavior with an older installed engine.
- `adaptorch_usage` is exposed in the default remote profile, so a client can read its own tenant usage window (plan level, period, used, limit, remaining, percentage) before starting expensive work. The tenant comes from `ADAPTORCH_CONTROL_PLANE_TOKEN`; the tool takes no arguments and a client-supplied tenant is rejected with `-32602`. The default remote surface is now nine tools.
- Usage responses are projected through an explicit allowlist, so control-plane internals (counter sources, database rows) never reach the client.
- `docs/tools.md` documents the usage fields and the `QUOTA_EXCEEDED` result shape returned when the period counter is exhausted.
- `packages/adaptorch-mcp/tests/test_engine_algorithm_parity.py`: fails closed when the exposed run schema, remote tool acceptance, capability projection, or docs drift from the installed engine's synthesis/topology/extractor constants.
- `packages/adaptorch-mcp/tests/test_tenant_usage_surface.py`: exposure, projection, sanitization, and client-supplied-tenant rejection for the usage surface.
- `make engine-local ENGINE_PATH=../adaptorch` installs a local engine checkout over the git pin so parity gates validate the current algorithm rather than the last published revision.

### Fixed

- The remote profile collapsed a control-plane refusal into `unsupported tool
  response format`, so a tenant whose MCP process had no provider credential saw
  nothing about the `X-Provider`, `X-Provider-Model` and `X-Provider-Key` headers
  the hosted deployment asks for. `CONTROL_PLANE_REJECTED` is now projected with
  its `status_code`; the message is forwarded verbatim only for 401/403 (the
  refusals whose detail is, by the control plane's contract, the instruction the
  caller needs), and every other status keeps the code and drops operator text.

### Changed

- Re-pinned the public engine lock from `22a4e388` to the latest published `b3bb2d90`, bringing the wrapper up to the current hosted control-plane contract (BYOK admission, verifier-gated selection availability, and judge-arbiter readiness). Working-tree MCP BYOK forwarding requires the accompanying local engine change; an older installed engine fails closed until that engine revision is published and the lock can advance again.
- Capability projection now preserves the engine-declared algorithm surface when the installed engine reports it: `supported_synthesis_modes`, `deprecated_synthesis_mode_aliases`, `topologies`, and `output_extractor_modes`. Parents without those fields still project cleanly, and malformed values fail closed as before.
- Documentation states the engine truth instead of implying five peer synthesis modes: `paper`, `robust`, `robust_lite`, and `stable_hybrid` are executed strategies, `fourier_aggressive` is a deprecated alias resolved to `stable_hybrid`, engine extractors are `final_answer` and `multiple_choice_letter`, and the MCP `none` extractor value is not forwarded to the engine.

## [0.5.1] - 2026-09-12

- Publish the current verified MCP wrapper as a new release; leave `0.5.0` yanked.
- Include the canonical ClassicMate proprietary `LICENSE` in wheel and sdist.
- Add `adaptorch-mcp-client`, an unambiguous wrapper launcher that cannot be
  overwritten by the engine's `adaptorch-mcp` console script. Retain the old name.
- Bound the engine dependency to `adaptorch[api]>=0.1.2,<0.2` so the planned
  code-free `adaptorch` meta-package cannot replace the required engine.
- No private-engine, API client, or CLI distribution is published by this MCP release.

## [0.5.0] - 2026-07-14

### Added

- `adaptorch_get_run` now advertises a closed MCP `outputSchema` and returns safe `structuredContent` alongside its legacy JSON text response.
- The default remote profile can expose the parent engine's bounded `correctness_wall` view, including verdict, blockers, advisories, evidence notes, and the non-authorizing claim boundary.

### Changed

- Bumped the standalone wrapper to `0.5.0` so the rebuilt artifact no longer collides with the released `0.4.2` code under the same version.
- Remote input descriptors and tool/resource responses are projected through explicit allowlists and fail closed on malformed parent contracts or unsupported nested output.

### Security

- Correctness Wall output is limited to sixteen 256-character entries per context list (covering the current parent contract), rejects proof/active-selector claims, and never exposes CEK records, selector scores, traces, diagnostics, or parent-provided structured side channels.
- The default remote surface remains eight tools; topology routing and trace oracles remain available only in the explicit `full` profile.

## [0.4.2] - 2026-07-11

### Changed

- Release pipeline only: GitHub Actions publishes with an environment-scoped PyPI token, authenticates the private core dependency during workspace install, and skips already-uploaded identical files. No wrapper runtime changes.

## [0.4.1] - 2026-07-11

### Changed

- Aligned the wrapper with the adaptor-page dashboard contract: documented the `ado_live_*`/`ado_test_*` (legacy `ak_*`) API-key story from `/app/api-keys`, and documented that engine-stamped `metadata.connector_source="mcp"` runs surface in the dashboard MCP status card and `/app/runs`.
- Diagnostics now report `formatRecognized` (boolean prefix check only) for the control-plane token so misconfigured credentials (for example a pasted dashboard JWT) are visible without exposing values.

## [0.4.0] - 2026-07-10

### Added

- Added a hardened MCP facade that continues to execute through the canonical parent AdaptOrch server/backend while defaulting to a strict remote tool/resource allowlist.
- Added regression coverage for exposure profiles, TLS/loopback policy, role-separated HTTP tokens, authenticated status endpoints, parent-tool compatibility, response redaction, and SSE event suppression.

### Changed

- Diagnostics now use `adaptorch_mcp.diagnostics.v2`: token presence remains visible, but token lengths are no longer reported; the payload also reports the active exposure profile, transport-policy validity, insecure-development opt-in, and honest algorithm-execution boundary.
- `adaptorch-mcp` and the HTTP app factory now use the hardened runtime instead of delegating directly to the parent CLI/factory.
- Split wrapper tests into focused modules to keep each touched test module below the repository's 250-pure-LOC review ceiling.

### Security

- The default `remote` profile hides local topology and trace oracles, blocks trace and verification-command controls, redacts algorithm-sensitive fields from all tool responses, suppresses MCP tool-event broadcasts, and disables sensitive run resources/completions.
- Remote control-plane HTTP is denied unless explicitly enabled for development; the MCP HTTP listener is loopback-only, status endpoints require bearer authentication, and the client-facing HTTP token must differ from the upstream token.
- Documented that these controls reduce exposure but cannot make distributed Python or black-box behavior impossible to reverse engineer.

## [0.3.0] - 2026-07-07

### Changed

- Re-pinned the delegated AdaptOrch engine dependency from `5b674a42` to `3a700afbb` in `uv.lock`, so the wrapper ships the latest engine algorithm surface (reproducibility beta, manifest canonical hash, router accuracy gate, quality-signal partial credit, configurable synthesis semantic weight, ensemble auto-preference).
- Removed public documentation and examples for the unsupported accuracy-profile preset surface (`ADAPTORCH_ACCURACY_PROFILE` and its four overrides); no shipped engine implements it.
- `docs/tools.md`: documented the two MCP prompts (`adaptorch_run_prompt`, `adaptorch_get_run_prompt`) and marked `adaptorch_cancel_run` as write/destructive.

### Added

- Documented installed-engine controls: `ADAPTORCH_REPRODUCIBLE`, `manifest_canonical_sha256`, `ADAPTORCH_ROUTER_ACCURACY_GATE`, `pass_rate_credit`/`quality_signal`, `ADAPTORCH_PAPER_SEMANTIC_WEIGHT`, `prefer_multi_model_ensemble_singleton`, and MCP `prefer_ensemble_singleton`.
- `tests/test_docs_truth.py` (fails if a phantom env symbol reappears or a documented `ADAPTORCH_*` is absent from the installed engine, and locks the publishing tag to the package version) and `tests/test_activation_surface.py`.

### Security

- Diagnostics now surface `ADAPTORCH_MCP_ALLOWED_ORIGINS` and guarantee `controlPlane.envError` never echoes a raw URL.

### Documentation

- Replaced benchmark-improvement claims with an honesty gate: publish improvement claims only with `n >= 50`, a Wilcoxon signed-rank test, and a 95% confidence interval.

## [0.2.1] - 2026-07-04

### Added

- Added redacted `controlPlane` diagnostics metadata so support output shows the default base URL, environment URL, resolved URL, source, and invalid-env status without printing token values.
- Added regression coverage for base-url normalization, invalid environment URLs, empty `--base-url=` fallthrough, `argv=None` behavior, and the local smoke default.

### Changed

- Changed default hosted control-plane base URL from `https://adaptorch.ai.kr` to `https://adaptorch.com` in `adaptorch_mcp.cli._HOSTED_BASE_URL`. Explicit `--base-url` and `ADAPTORCH_CONTROL_PLANE_BASE_URL` continue to take precedence; only the unset-fallback default changes.
- Hardened `adaptorch-mcp` base-url resolution: whitespace-only `ADAPTORCH_CONTROL_PLANE_BASE_URL` is treated as unset, valid environment URLs are trimmed before forwarding, invalid non-empty environment URLs raise `ValueError`, and empty `--base-url=` falls through to env/hosted defaults.
- Documented entrypoint-specific defaults: `adaptorch-mcp` falls back to the hosted control plane, while `adaptorch-mcp-smoke` intentionally keeps the local `http://127.0.0.1:8000` fallback.

### Security

- Redacted URL userinfo from diagnostics/config output and documented that base URLs must not embed credentials.

## [0.2.0] - 2026-06-20

### Added

- Expanded package and root documentation for stdio/HTTP execution, CLI command
  surfaces, environment variables, tool lists, doctor/smoke usage, example
  templates, publication checks, and security hygiene. These are documentation
  and example-template updates only; runtime defaults remain unchanged.

### Notes

- Historical note: this release documented an unsupported preset surface that is
  removed in `[Unreleased]`. Future improvement claims require `n >= 50`, a
  Wilcoxon signed-rank test, and a 95% confidence interval.

## [0.1.0]

### Added

- Initial installable MCP bridge delegating CLI + app factory to
  `adaptorch.mcp_server` (stdio + HTTP transports).
