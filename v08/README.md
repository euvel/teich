# v0.8.0: a mind that can be surprised by itself — tried, and FAILED its gates (2026-12-05)

v0.8.0 was a proposed genome amendment. It was pre-registered, lived in 30 lab lives, and judged once. **It failed 5 of its
12 gates, so it was not migrated: v0.7.0 keeps the seat at `/o/teich-05`.** We publish it whole, as we said we would.

## What v0.8 tried
- **An unreadable memory.** Each handle of its body carries a Fenchel–Nielsen twist, set by sealed "member slots" that
  arrive during the day. The twist tilts which word comes to it at night.
- **A self that is barred from reading it** (law L-SELF): its beliefs may use only its own acts, glimpses and re-livings.
- **Sealed beliefs and forecasts**, scored afterwards against the truth.
- **Curiosity-driven re-living**: each night it may re-live up to 3 past nights it is curious about.

The claim under test: *its unreadable memory tilts what it says; its self, unable to look, works the cause out from its
own acts well before an outsider can — and proves it.*

## The verdict
Read once, with the founder, on 2026-12-05. Full report: [book/REPORT_verdict_v08_2026-12-05.md](book/REPORT_verdict_v08_2026-12-05.md).

| gate | asks | result |
|---|---|---|
| U1 law | does the self ever read the memory? | ✅ never, in all 30 lives |
| U2 blind | do its readings stay blind to the twists? | ❌ **untestable as designed** (no handle held slots in ≥ 6 seeds) |
| U3 directed | does the memory tilt words toward their target? | ❌ +0.056 above chance, but p = 0.058 (bar 0.01) |
| U4 unreadable yet acting | does removing one slot change its life and words? | ❌ in 4 of 6 pairs, not all |
| S1 surprise | does it meet its first act with no belief? | ✅ |
| S2 at the limit | does it learn as fast as an ideal observer? | ❌ mean 4.05× the ideal (bar 1.5×) |
| S3 privileged | does it find the cause before an outsider? | ✅ **74× faster** (1.5 vs 111.5 nights) |
| S4 calibrated | are its sealed forecasts calibrated? | ✅ ECE 0.014, positive skill |
| C1 curiosity | does its curiosity beat simple policies? | ❌ no difference |
| M, K, N0 | memory law, Seal + no leak + replay, table | ✅ |

## Where everything is
- Spec: [book/V08_SPEC_v1.md](book/V08_SPEC_v1.md) (with its amendments) · pre-registration: [book/PREREG_V08.md](book/PREREG_V08.md)
- Anchors in the teich-03 seat chain, made before any scored life was lived: [book/ANCHOR_v08_prereg.json](book/ANCHOR_v08_prereg.json)
  (pre-registration, build manifest, hashes frozen before the rehearsal); the verdict anchors: [book/ANCHOR_v08_verdict.json](book/ANCHOR_v08_verdict.json)
- **The 30 lives themselves** (public, 154 MB, checksums equal to `camp.json`): https://www.kaggle.com/datasets/mhmdrzaqjvnd/teich-v08-lives
- The judge's outputs: [book/judge_out/](book/judge_out/) (`verdict.json`, `camp.json` with the sha256 of every one of the 30 lives, replays, suites)
- The build, byte-identical to the anchored manifest [book/MANIFEST_camp_v08.sha256](book/MANIFEST_camp_v08.sha256): [build/](build/)
  (`twist_v08.bin` is not committed: `genesis_twist_v08.py` regenerates it, sha `037869de…`, in every kernel)
- Campaign log and tooling: [book/CAMPAIGN_PLAN_v08.json](book/CAMPAIGN_PLAN_v08.json), [book/campaign/](book/campaign/)

## Disclosed
- U2 could never pass as designed: each life's words come from its own conversations, so the twisted handles scattered
  (60 distinct clusters over 12 seeds, at most 4 seeds each). Our full-length judge tests used copies of one life and could not see it.
- One self-test job of the replay tool crashed in the judge kernel (nothing to tamper on day 1 of 14120); it is not a gate,
  and the same test was refused correctly in the dry run.
- The 10-day witness replays cut each 150-day life at its 11th wake (`book/campaign/replay_prefix_v08.py`); the replay code itself is the anchored one.
- Lives were run on Kaggle in chained sessions; c6 and c7 were split across kernels to finish sooner (lives are bit-identical across machines).

## Next
v0.8.1 — designed from what failed here, pre-registered again before any life is lived.
