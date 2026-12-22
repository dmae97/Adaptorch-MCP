# Engine-delegated optional algorithm controls

These controls belong to the hosted `adaptorch` engine. The public client does not
implement or forward them. From this client you can set only `synthesis_mode`,
`output_extractor` and `prefer_ensemble_singleton`, as arguments of `adaptorch_run`.
Setting an `ADAPTORCH_*` variable from this table on your own machine changes nothing.

| Control | Scope | Verified behavior |
| --- | --- | --- |
| `ADAPTORCH_REPRODUCIBLE` | Benchmark/eval beta | Fixes benchmark clock/RNG sources and canonicalizes record timing/path fields. It does not cover live-provider outputs, parallel-suite record order, cassettes, traces, or report timing aggregates. |
| `manifest_canonical_sha256` | Benchmark manifest | Importable as `adaptorch.benchmarking.manifest_canonical_sha256`; hashes canonical nonvolatile manifest fields. |
| `ADAPTORCH_ROUTER_ACCURACY_GATE` | Online router | `point` is the default; `wilson` uses a Wilson lower bound for learned-model adoption. Pair with operator knobs such as `retrain_window`, `min_loo_accuracy`, `min_posterior`, `quality_floor`, `use_quality_weights`, `use_failure_evidence`, `exploration_rate`, `max_observations`, `cv`, and `kfold_k`. |
| `pass_rate_credit` / `quality_signal` | Online-router learning | `compute_quality` tries exact-answer token matching before fuzzy matching. `pass_rate_credit` is opt-in partial credit; do not claim it changes `AdaptOrchEngine` router feedback by default. |
| `ADAPTORCH_PAPER_SEMANTIC_WEIGHT` | Synthesis | Default is `0.35`. Nonzero semantic weight, plus CJK/Hangul inputs, use Python scoring rather than the native fast path. |
| `prefer_multi_model_ensemble_singleton` | Routing threshold | Tri-state: unset auto-enables when at least two ensemble providers exist and synthesis mode is not `direct`, unless an explicit debate-singleton preference wins; explicit `false` disables the auto preference. The MCP hint `prefer_ensemble_singleton` accepts `true`/`false`/`null` with the same semantics. |
| `synthesis_mode` | Synthesis | Supported modes are `paper`, `robust`, `robust_lite`, and `stable_hybrid`. `fourier_aggressive` aliases `stable_hybrid`. Serving-only `auto` asks the control plane to choose; it is not an additional engine algorithm. |
| `output_extractor` | Ensemble extraction | Engine extractors are `final_answer` and `multiple_choice_letter`. The MCP value `none` means "no extractor" and is not forwarded. |
| `verification_status` | Evidence report | `GET /v1/runs/{run_id}/evidence` adds `execution_status`, `verification_status` (`NOT_RUN`, `PASSED`, `FAILED`, `INCONCLUSIVE`) and `verification_source` (`vera_v2`, `verification_items`, `none`). Only an all-`PASSED` set of verifier checks is `PASSED`; a lone run-level check reports execution, so its verdict stays `NOT_RUN`. `adaptorch-client` 0.1.5 types all three; older servers leave them `None`. |
| `is_training_eligible` | Online-router learning | Only `verification` and `gold_label` outcome sources train the naive-Bayes router or update the LinUCB bandit; self-consistency and unrecorded sources are stored but never rewarded. Bandit state is saved as version 2, and a version 1 file replays only its eligible observations. |
| `ADAPTORCH_EVIDENCE_BASIS_ENABLED` | Control-plane switch | Off by default. When a control plane enables it, `GET /v2/runs/{run_id}/evidence` adds a per-check `basis`. This wrapper's remote profile does not expose the engine's `include_evidence_basis` argument. |
