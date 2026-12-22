# Measured benchmarks

Moved from the README on 22 December 2026. The text is unchanged apart from image paths and the removed price list.


## 1. GPT LUNA (`gpt-6-luna`) — Math accuracy vs 3x majority vote

AdaptOrch ON reaches **69.5% pooled accuracy** across AIME 2025, AIME 2026, and HMMT Feb 2025 (`n = 351` paired units), outperforming both single-call OFF (**+14.0 pp**) and 3x majority voting (**+12.3 pp**) while using **5.2% fewer tokens than 3x voting** (`3,227` vs `3,405 tok/Q`).

<p align="center">
  <a href="https://adaptorch.com/#onoff-bench"><img src="../assets/onoff-bench-h2h.svg" alt="AdaptOrch.com measured proof dashboard: 69.5% pooled math accuracy (+14.0pt vs OFF, +12.3pt vs VOTE x3), 3,227 tok/q (-5.2% vs VOTE x3), per-problem wins 35 vs 4 and 33 vs 8, and 9/9 Three.js zero-error renders" width="100%"></a>
</p>

<p align="center">
  <a href="https://adaptorch.com/#onoff-bench"><img src="../assets/benchmark-gpt-luna-three-arm.png" alt="AdaptOrch GPT LUNA three-arm math benchmark comparison across AIME 2025, AIME 2026, and HMMT Feb 2025: OFF 55.6%, VOTE x3 57.3%, AdaptOrch ON 69.5% with fewer tokens than voting" width="100%"></a>
</p>

| Benchmark | Type | n | OFF (1 call) | VOTE x3 (3 calls + majority) | AdaptOrch ON (ensemble of 3 + vote) | ON - OFF | ON - VOTE | OFF tok/Q | VOTE tok/Q | ON tok/Q |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| AIME 2025 | Math | 111 | 57.7% | 58.6% | **73.9%** | +16.2 pp | +15.3 pp | 1,110 | 3,308 | **3,129** |
| AIME 2026 | Math | 120 | 65.8% | 67.5% | **78.3%** | +12.5 pp | +10.8 pp | 1,095 | 3,182 | **3,076** |
| HMMT Feb 2025 | Math | 120 | 43.3% | 45.8% | **56.7%** | +13.3 pp | +10.8 pp | 1,188 | 3,719 | **3,468** |
| **All benchmarks (Pooled)** | **Pooled** | **351** | **55.6%** | **57.3%** | **69.5%** | **+14.0 pp** | **+12.3 pp** | **1,132** | **3,405** | **3,227** |

- **Per-problem wins (90 problems):** ON vs OFF — ON better **35**, OFF better **4** (`sign test p = 3.35e-07`, unit McNemar `p = 2.63e-09`). ON vs VOTE x3 — ON better **33**, VOTE better **8** (`sign test p = 0.000112`, unit McNemar `p = 8.91e-07`).
- **Wilson 95% CI (n = 351):** OFF `50.3%–60.7%`, VOTE x3 `52.0%–62.3%`, ON `64.5%–74.1%`. On all `n = 360` complete ON/OFF units, OFF is `55.8%` vs ON `69.7%` (`+13.9 pp`, McNemar `p = 1.55e-09`, `1,129` vs `3,221 tok/Q`).

> Scope (2026-11-23): `gpt-6-luna` (requested model ID, Codex OAuth, default sampling; provider did not attest the served model), 90 problems x 4 runs planned. `VOTE x3` runs 3 fresh direct calls per unit requiring 2 equivalent final answers (no majority on 131 complete units; 9/360 units excluded from all arms for missing direct samples). OFF and ON are historical runs; ON includes recovered no-answer timeouts with both attempts' tokens counted. Not an official leaderboard result.

## 2. Three.js WebGL scenes — OFF (1 direct call) vs AdaptOrch ON

Same prompt, same model (`Claude Opus 5.5` max effort), one run each. Across 9 interactive Three.js 3D scenes featured on **[adaptorch.com/#proof](https://adaptorch.com/#proof)**, AdaptOrch ON (`draft -> review -> final`, `sequential` routing + `robust` synthesis) achieved **9/9 zero-error WebGL renders** versus **7/9 for single-call OFF** at `2.65x` output tokens and `2.78x` call time.

> Try the interactive drag-wipe and side-by-side scene comparator live on **[adaptorch.com/#proof](https://adaptorch.com/#proof)** (or connect via MCP at **[adaptorch.com/mcp-docs](https://adaptorch.com/mcp-docs)**).

### Visual OFF vs ON comparison (captured from [adaptorch.com/#proof](https://adaptorch.com/#proof))

<table>
  <thead>
    <tr>
      <th width="16%">Scene</th>
      <th width="42%">OFF — 1 direct call</th>
      <th width="42%">AdaptOrch ON — draft &#8594; review &#8594; final</th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <td><strong>01. Voxel World</strong><br/><code>threejs-voxel-world</code><br/><em>Sky crash &#8594; Full world</em></td>
      <td>
        <a href="https://adaptorch.com/#proof"><img src="../assets/onoff/voxel-world-off.webp" alt="OFF: voxel world page after its sky shader failed to compile" width="100%"></a><br/>
        <strong>1 WebGL error</strong> · 15,075 tok<br/>
        Sky shader failed to compile (<code>patch</code> is a GLSL reserved word); blocked spawn, no minimap.
      </td>
      <td>
        <a href="https://adaptorch.com/#proof"><img src="../assets/onoff/voxel-world-on.webp" alt="ON: voxel world page with sky, clouds, lake, compass and terrain minimap" width="100%"></a><br/>
        <strong>0 browser errors</strong> · 52,376 tok<br/>
        Sky &amp; clouds compiled, solar cycle, sunlit lake, open terrain, compass and live minimap.
      </td>
    </tr>
    <tr>
      <td><strong>02. Black Hole</strong><br/><code>threejs-black-hole</code><br/><em>Basic disk &#8594; Doppler HUD</em></td>
      <td>
        <a href="https://adaptorch.com/#proof"><img src="../assets/onoff/black-hole-off.webp" alt="OFF: black hole page with basic disk and minimal controls" width="100%"></a><br/>
        <strong>0 errors</strong> · 14,190 tok<br/>
        Muted lensing, basic accretion ring with 3 minimal footer buttons; no speed slider or Doppler toggle.
      </td>
      <td>
        <a href="https://adaptorch.com/#proof"><img src="../assets/onoff/black-hole-on.webp" alt="ON: black hole page with Doppler beaming, lensing streaks and speed controls" width="100%"></a><br/>
        <strong>0 errors · 7 review fixes</strong> · 44,587 tok<br/>
        Relativistic Doppler beaming, curved starfield, speed slider, telemetry console and Doppler toggle.
      </td>
    </tr>
    <tr>
      <td><strong>03. Medieval Village</strong><br/><code>threejs-medieval-village</code><br/><em>Flat pond &#8594; River &amp; bridge</em></td>
      <td>
        <a href="https://adaptorch.com/#proof"><img src="../assets/onoff/medieval-village-off.webp" alt="OFF: medieval village page with flat circular pond" width="100%"></a><br/>
        <strong>0 errors</strong> · 30,354 tok<br/>
        Flat circular pond with hard clipped shoreline and overexposed lantern bloom.
      </td>
      <td>
        <a href="https://adaptorch.com/#proof"><img src="../assets/onoff/medieval-village-on.webp" alt="ON: medieval village page with winding reflective river and wooden bridge" width="100%"></a><br/>
        <strong>0 errors · 9 review fixes</strong> · 71,396 tok<br/>
        Winding reflective river, wooden bridge, golden dusk mist, chimney smoke and fireflies.
      </td>
    </tr>
    <tr>
      <td><strong>04. Planet Scene</strong><br/><code>threejs-planet-scene</code><br/><em>OFF vs ON render</em></td>
      <td>
        <a href="https://adaptorch.com/#proof"><img src="../assets/onoff/planet-scene-off.webp" alt="OFF: Three.js planet scene from 1 direct call" width="100%"></a><br/>
        <strong>0 errors</strong> · 14,015 tok (1 canvas)
      </td>
      <td>
        <a href="https://adaptorch.com/#proof"><img src="../assets/onoff/planet-scene-on.webp" alt="ON: Three.js planet scene after AdaptOrch draft-review-final" width="100%"></a><br/>
        <strong>0 errors</strong> · 34,678 tok (1 canvas)
      </td>
    </tr>
  </tbody>
</table>

| Metric | OFF (1 direct call) | AdaptOrch ON (`draft -> review -> final`) |
| --- | --- | --- |
| Zero-error browser renders | **7 / 9** | **9 / 9** |
| Model calls | 9 | 27 |
| Total output tokens | 135,557 | 359,102 (2.65x) |
| Total call wall time | 4,823 s | 13,409 s (2.78x) |

| Scene | OFF errors | ON errors | OFF out tok | ON out tok | Observed OFF vs ON outcome |
| --- | ---: | ---: | ---: | ---: | --- |
| `threejs-voxel-world` (landing featured) | **1** | **0** | 15,075 | 52,376 | OFF sky shader failed to compile (`patch` GLSL reserved word); ON rendered full sky, clouds, lake, compass, and terrain minimap |
| `threejs-black-hole` (landing featured) | 0 | 0 | 14,190 | 44,587 | OFF basic accretion ring with 3 minimal footer buttons; ON review caught 7 defects with stronger Doppler lensing and speed/Doppler HUD |
| `threejs-medieval-village` (landing featured) | 0 | 0 | 30,354 | 71,396 | OFF flat circular pond and clipped shoreline; ON review caught 9 defects with winding reflective river, bridge, and dusk mist |
| `threejs-rubik-cstech` | **2** | **0** | 10,860 | 30,055 | OFF returned a build script instead of HTML (`THREE is not defined`, 0 canvases); ON rendered valid interactive WebGL canvas |
| `threejs-rubik-iaen` | 0 | 0 | 16,279 | 41,565 | Both 0 errors (1 canvas); OFF still loading at 15 s, confirmed rendered at 60 s |
| `threejs-self-building-city` | 0 | 0 | 14,471 | 35,636 | Both 0 errors; OFF still loading at 15 s (confirmed rendered at 60 s); ON ready with 1 canvas |
| `threejs-planet-scene` | 0 | 0 | 14,015 | 34,678 | Both 0 errors (1 canvas) |
| `threejs-solar-system` | 0 | 0 | 6,534 | 19,188 | Both 0 errors (1 canvas) |
| `threejs-spiral-galaxy` | 0 | 0 | 13,779 | 29,621 | Both 0 errors (2 canvases) |

> Scope (2026-11-24): Local AdaptOrch engine (`run_task`, 3-node `draft -> review -> final`, `sequential` + `robust`, 0 reroutes, 9/9 `OK`); headless Chrome + SwiftShader software WebGL (screenshots at 45 s on [adaptorch.com/#proof](https://adaptorch.com/#proof), 15 s/60 s checks in source records), 1 run per prompt. Not a blind quality evaluation and not an official leaderboard result.

## 3. Synthetic paired ledger regression (directional, failed gates)

<p align="center">
  <a href="https://adaptorch.com"><img src="../assets/benchmark-paired-banner.svg" alt="AdaptOrch measured paired run — baseline 86.7% vs verified 100.0% on 30 shared ledger tasks, +13.3pp, 95% CI [+3.3, +26.7]" width="100%"></a>
</p>

Both arms see the **same 30 units, same seeds, same session** (gemma-4-31b on
Cerebras), so the paired delta cancels run-to-run drift:

| Arm | Accuracy |
| --- | --- |
| Baseline (robust, no verifier gate) | 86.7% |
| **With AdaptOrch verifier gate** | **100.0%** |

Paired delta **+13.3pp**, 95% CI **[+3.3, +26.7]** on this ledger family.
The aggregate verdict and predefined family gate **did not pass**. The public
[evidence JSON](https://adaptorch.com/data/adaptorch-benchmarks.json) records
`significant=false`, `aggregate_significant=false`, `gate_passed=false`, and
`official_claim_allowed=false`. Treat this as directional, not proven.

> Scope: internal reproducible regression evidence on a synthetic ledger
> suite (evidence experiment `paired_confirmatory_ledger`, full run IDs and
> reproduce commands shipped with the core repository). Not an official
> third-party benchmark.
