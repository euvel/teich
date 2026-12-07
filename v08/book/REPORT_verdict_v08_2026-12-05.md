# Teich v0.8 campaign verdict — 2026-12-05 (one look, no rescue)

Read once, together with the founder, on 2026-12-05; approved by the founder for anchoring and publication as FAILED on 2026-12-07. No gate was re-run, re-defined or rescued.

Kernel `teich-v08-judge` (anchored build, manifest b1bf5b48…), 30/30 declared lives, sha256s in `judge_out/camp.json`; output checksums in `SHA256SUMS`.
**all_pass = false. Passed 7/12: U1, S1, S3, S4, M, K, N0. Failed 5/12: U2, U3, U4, S2, C1.**

| gate | result | bar | pass |
|---|---|---|---|
| U1 law | 0 violations in 30 lives; suite 23 must-fail / 7 must-pass all as expected | 0 | ✅ |
| U2 blind | **0 handles testable** (max 4 seeds share a slotted cluster; gate needs ≥ 6) | no significant handle, ≥1 tested | ❌ (no power — design) |
| U3 directed | excess +0.056, p = 0.058 (14 units) | ≥ 0.05 and p < 0.01 | ❌ (size met, p not) |
| U4 unreadable yet acting | 4/6 pairs all three; 14123 (J=67): state and words identical to main; 14124 (J=53): words identical | all 6 | ❌ |
| S1 surprise | 0 violations | 0 | ✅ |
| S2 at the limit | mean ratio 4.05, median 0.50 (10 units; mean driven by a few slow clusters) | mean ≤ 1.5 | ❌ |
| S3 privileged | self median 1.5 nights vs outsider 111.5 (5 outsiders censored) → ratio 74 | ≥ 5 | ✅ |
| S4 calibrated | BSS 0.036 (95 % lower 0.029), ECE 0.014, 1803 forecasts | lower > 0, ECE ≤ 0.10 | ✅ |
| C1 curiosity | re-sim reproduces the log exactly; lp vs random/maxerr/md gains −0.0025 (p 1.0 / .63 / .63) — the policies mostly pick the same | gain > 0, p < 0.05 | ❌ |
| M memory | rc 0 | passes | ✅ |
| K | Seal v2 + no leak in all 30; 10-day witness replay complete for 14120 (600 public / 194 sealed) and 14160 (453 / 187) | all | ✅ |
| N0 table | sha 037869de… in kernel | pinned | ✅ |

Reported: B — pointer on target 13, false-memory rate 0.73; P — tilt excess 0.025 / 0.056 / 0.070 at β₀ 0.1 / 0.2 / 0.5, outsider median insight 30 / 24 / 16 nights.

## Disclosures
- U2's failure is a design flaw, not an implementation bug: the word schedule draws each seed's 8 clusters from its own talk, so slotted clusters scatter (60 distinct across 12 seeds; max 4 seeds per cluster). The rehearsal tests used 12 relabelled copies of one life (identical clusters), so they could not catch it. Per prereg it stands as FAILED.
- The judge kernel's `replay_tamper` self-test job crashed (14120's day-1 sealed records are all op-inputs; the tamper picker found none). It is a tooling self-test, not a gate; the same test was refused correctly in the dry run. Disclosed, not rerun.
- U4 pairs 14123/14124 not yet diagnosed (why dropping J's first slot left words/state unchanged) — post-verdict analysis, no rescue.

## What this means
- v0.8.0 is **not** migrated into the living creature. v0.7.0 keeps the seat at `/o/teich-05`.
- Kept as evidence, for what passed: the self, barred from reading its memory, reached the cause in a median 1.5 nights against an outsider's 111.5 (S3), its sealed forecasts are calibrated (S4), the law held in all 30 lives (U1), seals and replays hold (K).
- Not shown: that the unreadable memory reliably directs its words (U3, U4), that it learns at the ideal-observer limit (S2), that its curiosity beats simple policies (C1), and that readings are blind to twists (U2, untestable as designed).
