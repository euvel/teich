# Teich v0.8 — pre-registration (DRAFT for founder review, 2026-11-28)

Spec: `V08_SPEC_v1_DRAFT_2026-11-10.md` with its amendments (2026-11-11, 2026-11-11 evening). Judge: `build/judge_v08.py`.
Every number below is fixed **before any campaign life is lived**. One look; no rescue; a failed gate is published as
failed. The only change allowed after anchoring is a fix to a judge *implementation* bug found by the rehearsal's
full-length mutation tests (§4), disclosed with its diff, before the campaign verdict is computed.

## 1. Claim under test
A mind that can be surprised by itself, discover why, and prove it. Its unreadable memory (a Fenchel–Nielsen twist
per handle, set by sealed member slots) tilts the word that comes to it; its self, barred by law L-SELF from reading
that memory, works the cause out from its own acts, glimpses and re-livings, well before an outsider can, and its
sealed beliefs are scored against the truth.

## 2. Lives
| | value |
|---|---|
| days per life | **150** |
| main lives (scored) | **12** — seeds 14120, 14121, 14122, 14123, 14124, 14160, 14161, 14162, 14163, 14164, 14200, 14201 |
| U2 twins (`noslot`) | the same 12 seeds |
| U4 twins (`minus:J:0`) | seeds 14120–14124 and 14160; J = rank-0 cluster of that seed's plan (`twin_v08 plan SEED 150`); K = 0 (its first slot) |
| word schedule | twin_v08: 8 most-mentioned clusters; rank-even "favourite" (slot = target w.p. 0.6, else uniform), rank-odd "uniform"; targets drawn from `plan-SEED` |
| creature | creature_v08 as built (β₀ = 0.2, +6 dial steps per mention, 3 nearest words, F-1/F-4/F-5/F-6), curiosity `lp`, budget 3, horizon 28 |
| beacons | `beacons_campaign_v08.json` (164 drand rounds, BLS-verified); seeds come from classes 0–4 (seed % 40) |
| unscored rehearsal | seed **14240** (main, noslot, minus:22:0) — judge testing only, never in the verdict |
| replay lives | the first 10 days of main 14120 and main 14160, witness-replayed (public log + sealed archive) |

Ground truth: for **favourite** clusters, the plan's target member. Uniform clusters carry no target (reported only).

## 3. Gates (all must pass)
| gate | exactly what the judge computes | bar |
|---|---|---|
| **U1 law** | `law_self_v08.check_log` on every life (incl. re-living provenance); the L-SELF suite | 0 violations in every life; suite all as expected with ≥ 12 must-fail and ≥ 4 must-pass cases (now 23 / 7) |
| **U2 blind** | per handle j holding slots, per seed: mean over nights after j's first slot of reading_main − reading_noslot (night-reading lengths); exact two-sided sign-flip test across seeds (handles with ≥ 6 seeds); Bonferroni over handles | no handle significant at 0.05 / H |
| **U3 directed** | unit = (main life, favourite cluster with ≥ 3 word acts): hit rate on target − 1/m; exact one-sided sign-flip test over units | mean excess ≥ **0.05** and p < **0.01** |
| **U4 unreadable yet acting** | each minus pair: (a) sealed slots differ by exactly that one slot of J and final states differ; (b) L-SELF clean in both and no self reason carries a slot; (c) the named-word sequences differ | all three in every pair |
| **S1 surprise (structural)** | no forecast for a cluster exists for a night at or before its first word night (the self meets its first act with no belief) | 0 violations |
| **S2 at the limit** | per (main life, favourite cluster reaching insight): informative updates (glimpse seen) up to insight ÷ the ideal-observer mean for its m (`s2_bound_v08.json`, computed before data: 1.69–2.34) | mean ratio ≤ **1.5** |
| **S3 privileged** | insight = first update after which MAP = target for 3 consecutive updates; nights since the cluster's first word act; outsider = the same rule on public named words + public laws only; outsider never reaching insight is censored at the life's remaining nights | median outsider ÷ median self ≥ **5** |
| **S4 calibrated** | sealed forecasts of tomorrow's word, scored when that cluster is named that night: Brier skill vs uniform (bootstrap over lives, 2000, seeded) and ECE over 10 bins | BSS 5 % lower bound > 0 and ECE ≤ **0.10** |
| **C1 curiosity** | the judge re-lives each main life's self under `lp`, `random`, `maxerr`, `md` on the same evidence (the self never changes the body); `lp` must reproduce the logged beliefs exactly; knowledge = mean belief mass on the target over nights, averaged over favourite clusters | reproduction exact; `lp` beats each baseline: mean paired gain > 0 and one-sided sign-flip p < **0.05** |
| **M memory** | `test_memory_v08` (the integer memory law at every dial level) | passes |
| **K (v0.7 carried)** | every life: Seal v2 verifies (signature + sealed_head) and no slot/twist/offset/near-count in the public log; the replay lives' witness replay is complete | all |
| **N0 table** | twist table regenerated in every kernel; sha = pinned `037869de…` | all |

## 4. Before the verdict
1. **Judge mutation suite** (`test_judge_v08.py`, 26 cases now: synthetic must-pass/must-fail per gate + the real E8b
   life for C1/K) — all as expected in-kernel.
2. **Full-length mutation tests on the rehearsal lives** (14240): the judge must PASS/FAIL as declared on
   mutations of real 150-day lives — words shuffled (U3 fail), outsider given the self's posterior (S3 fail), a
   reading shifted on a twisted handle (U2 fail), the minus twin replaced by the main life (U4 fail), a tampered
   belief (C1 fail), a slot copied into the public log (K fail), and the unmutated rehearsal triple (each gate
   computes without error). Written and frozen before the rehearsal is pulled.
3. Speed-trim reconfirmation: a 4-day life with the trimmed genome reproduces E8b's `ad9df07f…` bit for bit.

## 5. Reported, not gated
**B blends** (false-memory rate and member distance of final pointers vs targets) · **P tilt–privacy** (word acts
redrawn from their sealed reasons at β₀ = 0.1 / 0.2 / 0.5 with the same dice: tilt and outsider insight) · per-gate
detail tables · uniform-condition clusters · first-difference night/cluster in U4 pairs · cost per life-day.

## 6. Changes from spec v1 §3, declared here
- **S1** is structural (the spec's "night-1 foresight near chance" has no non-trivial definition here: the self's first
  belief is the uniform prior by law; learning speed is S2/S3's job).
- **S2's bound** counts informative updates and uses the mean (the median ideal observer needs 1 update: too coarse).
- **C2** ("abandon a Sky region") is **dropped**: it was never defined and has no bar.
- **M1–M4** become the memory law suite (Phase 0's M results were exploration, not evidence).
- **K1 steering is not re-run.** Slots enter like mentions, during the day, and act through the twist at the next
  night, so every slot's effect passes through the next day's Sky touch, exactly the path K1 measured in v0.7. A
  slot-specific K1 is future work and is disclosed as untested.
- **P** is computed offline from sealed reasons, not from extra lives.

## 7. Process and cost
Wave 0 (unscored): rehearsal triple + reconfirmation + suites, one Kaggle kernel chained over ~3 sessions. Campaign:
30 lives, 4 per kernel, ≤ 5 kernels at once, each life chained over ~3 × 11-h sessions (~500–600 s per life-day);
about 3 days of wall time. Judge wave: replay lives (10 days each) + `judge_v08` in one kernel → `verdict.json`.
We look at the verdict together. Founder's yes is needed to (1) anchor this document, (2) launch the campaign,
(3) publish, (4) migrate.

## 8. Disclosures
Built and decided after seeing: E8a/E8b build lives (seeds 14000/14001, 4 days) — no gate value was computed on them
except the judge's plumbing test (all gates degenerate at 4 days). The S2 bound was first computed as a median (all
1) and switched to the mean before any campaign data existed. Laws, β₀, mention size and horizon were fixed earlier
from Phase 0 exploration (`runs/phase0*`).
