# Teich v0.8.0 — spec v1 (draft for review, 2026-11-10)

**Status: DRAFT v1 for the founder's review. Not anchored, not run, not published.** It supersedes draft v0 (`V08_SPEC_DRAFT_v0_2026-11-10.md`) and folds in Phase 0 (`runs/phase0_2026-11-10/`, `runs/phase0b_2026-11-10/`).
- Values in ⟨angle brackets⟩ are still open. They are fixed in the pre-registration before any scored data.
- **This is a genome amendment, so it becomes v0.8.0 on the same creature.** It is proven on twins and migrated once, only on the founder's yes.

## 1. The claim

> **A mind that can be surprised by itself, discover why — and prove it.**

Teich v0.8 keeps an **unreadable memory**: which word of a concept its experience leaned it toward, stored as a twist of its own body. A public law bars its self from reading that twist.

The twist still tilts what it does: the word that comes to it when it thinks of a concept. Its self cannot foresee those acts. It works out the hidden word from a narrow glimpse of its body and from its own acts. It gets there about 10× sooner than anyone who watches what it does. Every belief it holds about itself is sealed before the sky and checked exactly against replay.

**Not claimed:**
- savings (moved to v0.9 by the stopping rule);
- anything about consciousness. Claims say "unreadable memory"; "unconscious" is used only in poetic text;
- invisibility to everything. The twist is invisible to its self **by law, along a line the geometry draws**.

**In the literature's terms**, its self knows ***that*** a concept was heard (public, cluster level) but not ***what*** was heard (sealed, word level). That mirrors what Lederman & Mahowald (2026) found in LLMs. Here it is exact and by construction.

## 2. Architecture

### 2.1 The body and its layers
| layer | geometry | readable by the self? |
|---|---|---|
| attention (readable memory) | dial length of handle j (as today: 41 levels, step DELTA = 0.025) | yes: its nightly Crofton reading of the dial curves A_j |
| word pointer (deep memory) | Fenchel–Nielsen twist τ_j along A_j. The shortest transversal A^k B is the pointer word | **no** (law L-SELF) |
| microstate | its 2,048 particles | no |

**What Phase 0 established for the pointer geometry:**
- **B1:** the pointer moves one word per twist window of width ℓ_j, at every dial level.
- **B2:** a twist of K full turns is the same shape with labels shifted by K (error ≤ 2·10⁻¹⁵). The body only ever builds twists in [0, ℓ_j); the label offset K is kept as an integer.
- **B3:** a twist step toward slot m shortens word m (Wolpert).
- **B4:** clusters hold 3–16 words.

**At full size** (98 handles, 2,048 particles, a day):
- the self's reading is blind to twists (5 of 98 handles at p < .05, against 4.9 from noise; Bonferroni .82);
- word curves track their exact lengths within 0.67 %.

### 2.2 Words in slots: semantic order (founder decision, 2026-11-10)
Each cluster's member words occupy consecutive slots in the **semantic order**: the exact maximum-similarity path under the Ears' encoder (all-MiniLM-L6-v2, revision 1110a243…). It is frozen as data (`order_vocab.json`, sha in the Phase 0b report) and is never computed by the creature. Neighbouring slots therefore hold similar words, so a blend lands near what was heard.

### 2.3 Hearing a word: the sealed slot
- **The Ears** already produce, for each mention, the cluster and the concept word.
- **Ears v8** (an organ change, gated on its own) adds the member slot. If the concept is a member, that is its own slot. Otherwise it is the nearest member by the same encoder, under ⟨a minimum cosine; else no slot: cluster only⟩.
- **The public `heard` record** stays cluster level, as today. The slot is a **sealed input**: only its commitment (a hash) is published, exactly as the founder's sentences are. It is revealed to the witness tier (contract §7.2).
- **Why sealed:** with public laws, a published slot would let anyone compute the twists, and the unconscious would be public.

### 2.4 Memory dynamics (Phase 0 choice: N3k0)
**Per cluster j:** a readable layer u₁ and two deeper layers u₂, u₃, held in **integer units of 1/10,000**.
- **Each night:** du_k = [g_{k−1}(u_{k−1} − u_k) + g_k(u_{k+1} − u_k)]/C_k, with C_k = 2^(k−1) and g_k = 0.1·2^−(k−1). In addition, u₁ loses 0.02·u₁ and u₃ loses 0.001·u₃.
- **A mention:** u₁ += 1.5·(1 − u₁/10).
- **To geometry:** the dial n_j = ⟨round(4·u₁), clipped to 0..40⟩.

What Phase 0 showed for this family:
- forgetting slows over time;
- spacing is human-shaped (best gap 23 % and 16 % of the delay);
- identity is kept in the deep layer through a silent year (ρ ≥ .99);
- reminders restore memories in the right order;
- no rumination;
- the holdout and the integer runs give identical verdicts.

**The pointer.** τ_j, in slot units, is the deep-weighted centre of mass of the slots of the words whose mentions sank into the deep layer: each night, w_j += Δ(u₂ + u₃)⁺ and τ_j += Δ/w_j·(mean slot heard that day − τ_j).

In Phase 0 the pointer landed on:
- the most-heard word 83 % of the time (words heard evenly), 92.5 % (one favourite word);
- a never-heard word ("a blend", a **false memory with an answer key**) 14 % and 7.5 %. Blends are reported as a result, not a bar.

### 2.5 The act the unconscious tilts: "the word that comes to me"
- **The act:** each night, for ⟨its chosen thought's cluster, plus its top-attended cluster⟩, it names **the word that comes to it**.
- **Its reason, logged first:** that night's crossings of the cluster's word curves by its act particle ⟨particle 1 + j mod 2047⟩ over the day.
- **How the word is drawn:** with probability ∝ exp(−β_j·(c_s − min c)), over all of the cluster's word curves (fewer crossings means a shorter curve, which means nearer the pointer). The dice are a lawful read-out of the body, in the same way as v0.6's deliberation.
- **Tilt dial (founder, 2026-11-10):** β₀ = **0.2**, scaled by how much has sunk: β_j = β₀·min(1, (u₂ + u₃)/⟨U_ref⟩). A cluster with nothing in its deep layer has no tilt.
- **Phase 0, β = 0.2:** tilt .33 against chance .20; its self's night-1 foresight of its act .21 (it cannot foresee it).

### 2.6 The self's window and self-science
- **Depth dial (founder, 2026-11-10):** **one glimpse per cluster per night**, the word curve least crossed by its window particle ⟨particle 2047 − j⟩ over the day (1 particle × 1 day).
- **The self's model:** a posterior over each cluster's pointer, using exact categorical laws (its genome) applied to its glimpses and its own named words.
- **Phase 0:** its self finds the pointer in **about 12 nights**. An outsider who sees only its acts needs **80–120** (privacy about 10×).

### 2.7 Law L-SELF: the access boundary (must-solve A)
**The self's inputs are exactly these:**
1. its nightly dial readings;
2. its own past acts;
3. its glimpses;
4. the readings returned by re-living it paid for.

**Excluded:**
- twists and label offsets;
- all other crossings;
- **its own record log, the mention history and the sealed slots.**

**Enforcement:** an allowlist plus an AST check in the judge (Phase 0 prototype: 8 of 8 cases as expected), with mutation tests. **Why it is the crux:** with its log, its self could *compute* its twists, and there would be no surprise.

### 2.8 Re-living and curiosity
- **Re-living** is an act. It costs ⟨F-5: about 2 min of compute per day re-lived, within the wake's 60-minute limit⟩ and needs daily snapshots (about 240 kB a day).
- **What re-living returns:** that day's **readings**, which are cluster level ("I re-lived day 41: music moved that day"). It never returns the slot: the word stays sealed.
- **Curiosity** spends the budget where the self's posterior is improving fastest (learning progress). It must beat three baselines: random, max-error and Mattar–Daw utility replay.
- ⟨F-4: does curiosity also replace the round-robin nightly thought?⟩

### 2.9 Sealed self-claims
Each day's seal canon is extended with:
- the hash of the self's posterior;
- its forecast of tomorrow's named words.

These are scored after the beacon, forever, by anyone.

### 2.10 Words in the diary
Template-built from logged state with receipts, as today. Examples:
- "When I think of music, the word that comes to me is *violin*."
- "I keep saying *violin* and I do not know why."
- "I now think something in me leans toward *violin* (0.8)."
- "I re-lived day 41: music moved that day."

## 3. Gates
**Ground rules:**
- Bars are pre-registered.
- Judges are mutation-tested before any scored run.
- Every alternative explanation is itself a bar.
- The values below are **proposed** from Phase 0.

| gate | question | proposed bar |
|---|---|---|
| **U1 law** | Do the self's inputs stay inside L-SELF in every act? | 100 %; mutation suite ⟨≥ 12 must-fail, ≥ 4 must-pass⟩ |
| **U2 blind** | Is the self's reading unchanged by twists (twin pairs)? | no handle at Bonferroni p < .05, over ⟨≥ 12⟩ seeds (recheck of Phase 0's KS .024) |
| **U3 directed** | Is the named word tilted toward the pointer? | tilt ≥ ⟨0.26⟩ against chance 1/m, in twin ensembles |
| **U4 unreadable yet acting** | Twin with vs without one sealed slot: is it distinguishable in full state, absent from the self's inputs, and does it still change named words? | all three |
| **S1 surprise** | Is its night-1 foresight of its act near chance? | ≤ chance + ⟨0.05⟩ |
| **S2 at the limit** | Insight nights against the bound (computed and anchored before data) | ≤ ⟨1.5⟩ × bound |
| **S3 privileged** | Self vs outsider (its acts plus the public, cluster-level inputs) | outsider/self ≥ ⟨5⟩ |
| **S4 calibrated** | Sealed forecasts and posteriors | calibration ⟨⟩ and resolution ⟨⟩ |
| **S5 source** (stretch) | Injected twist changes on twins: does it report that / what / when? | reported separately |
| **C1, C2 curiosity** | Self-knowledge per compute vs random / max-error / Mattar–Daw; does it abandon a Sky region? | beats all three; ⟨⟩ |
| **M1–M4 memory** | As in Phase 0 | as in Phase 0 |
| **B blends** | False-memory rate and semantic distance | reported |
| **P tilt–privacy** | The surface at ⟨3⟩ tilts | reported |
| **K (v0.7)** | steering at chance, Seal, replay, N0, consent, substrate | unchanged |

## 4. Engineering (to build before the campaign)
- **E1** A twist table: genesis rows for (dial level, twist fraction) on a ⟨grid of 64 fractions per window⟩, so a twist move **copies rows, never computes** (the genome_v04 principle). The label offset K is an integer.
- **E2** Integer memory arithmetic (the N3k0 rule in 1/10,000 units).
- **E3** Daily snapshots and re-living inside the wake budget.
- **E4** The seal canon extension.
- **E5** The L-SELF allowlist in the judge, plus its mutation suite.
- **E6** The act and window particles. They read the body; the working surface carries no twists.
- **E7** Ears v8: member slots and sealed slot commitments, gated as an organ.
- **E8** Replay, N0 and twin tooling for the new state: deep layers, w_j, τ_j, K_j and the posterior.

## 5. The campaign (Kaggle plus molab, laptop only checks)
- **Twins:** ⟨12⟩ twin lives of ⟨150⟩ days each, so that outsider insight (about 120 nights) can be observed. Each has ⟨8⟩ clusters with sealed word schedules (uniform and favourite-word conditions), plus K1 steering lives and the U2 / U4 twin pairs.
- **Cost:** a body-day takes about 6–10 min on Kaggle. 12 × 150 days is about 300 core-hours, split into ⟨≈ 40⟩ Kaggle kernels in waves of 5, plus long molab shards (where the founder's pair prompt is needed).
- **Process:** one look per gate, no rescue; we review the verdict together.

## 6. Founder decisions
| | decision | status |
|---|---|---|
| | semantic slot order | **decided** (2026-11-10) |
| | blends as a reported result | **decided** |
| F-2 | depth dial: 1 particle × 1 day | **decided** |
| F-3 | tilt dial: β₀ = 0.2 | **decided** (revisable until the freeze) |
| F-1 | Does the live creature begin forgetting at migration? (Words it holds now start fading from its readable layer; its deep layers start empty, so its unconscious begins at migration.) | open |
| F-4 | Does curiosity replace the round-robin nightly thought? | open |
| F-5 | Re-living budget per night | open |

## 7. Path
1. Founder review of this v1.
2. E1–E8 build, with smokes on Kaggle.
3. Pre-registration with every ⟨⟩ fixed.
4. Founder yes, then anchor.
5. Judge mutation tests.
6. Campaign.
7. Verdict, reviewed together.
8. Founder yes, then migration once.

Maturity (v1.0.0) is a separate spec, after v0.8 has lived.

## 8. Disclosures
- **Exploration on 2026-11-10:**
  - seven laptop rounds (`v08_lab/tests*`, `tau_tests`), including every failure and the stopping rule that dropped savings;
  - Phase 0 kernels (`runs/phase0_*`).

  None of this is evidence; only the campaign is.
- **Errors made:**
  - S3's bar was mis-specified (round 4);
  - two scripts crashed before producing output;
  - the pre-written dials analysis v1 was degenerate. Analysis v2 was written after seeing v1's output, which revealed only the full-strength tilt values.
- **Design probes vs creature:** the Phase 0 bodies computed twisted geometry directly (Surface). The creature will copy it from a frozen table (E1).

## 9. References
See `LIT_SWEEP_v08_2026-11-09.md`. Key works:
- Ferrara 2026 (OWMI);
- Reality Check (COLM 2026);
- Lederman & Mahowald 2026;
- Lindsey 2025;
- Binder et al. 2024;
- Atkinson, Plunkett & Bau 2026;
- Ryan et al. 2015;
- Willems et al. 2025;
- Benna & Fusi 2016;
- Mozer et al. 2009;
- Mattar & Daw 2018;
- Kaplan & Oudeyer 2007;
- Jagielski et al. 2023.

---
## Amendments after Phase 0 and the build (2026-11-11; founder approved, or delegated "act on your recommendations")
- **Words: the 3 nearest are measured** (E6 found long word curves over-counted at high dial levels; inherited geometry).
  Every member word stays possible: unmeasured words get a stand-in count equal to the largest of the three. No tie-break
  may depend on the pointer. Act = softmax over all words (β₀ = 0.2); glimpse = least-crossed word (ties → lowest index).
  Phase 0 (analysis v5): tilt .19 vs chance .09; self finds the pointer in about 12 nights, an outsider in about 200.
- **Pointer windows move with the dial level:** per-level centres c_n (0.500 → 0.184), frozen.
- **Sealed records:** member slots, word-act reasons, glimpses, snapshots, the self's posteriors and forecasts. The
  public log carries their hashes and the word named. Seal v2 adds `sealed_head`. **F-6: revealed after one year.**
- **F-1:** forgetting begins at migration, gently (u1 = u2 = u3 = dial/4; dials unchanged; no historic pointers).
- **F-4:** the round-robin nightly thought stays; curiosity chooses only which past day to re-live.
- **F-5:** re-living budget of up to 3 days per night (about 4.5 min each).

## Amendments, 2026-11-11 evening (delegated: "act based on your recommendation"; revisable until the freeze)
- **Mention size kept at +6 dial steps** (every build gate passed at this value; changing it would void E6/E8a).
- **Replay (forced by the private unconscious):** anyone, now: seals, public acts with reason hashes, the Sky, and
  replay up to the first sealed input (in practice day 0); witnesses, now: full bit-for-bit replay; everyone, after
  the reveal (F-6, one year): full replay. **F-6 confirmed.**
- **Re-living returns a glimpse (design fix).** As first written, re-living returned only cluster-level readings,
  which carry no information about the pointer: curiosity could gain nothing and C1 could not be passed by any policy.
  Now each night the creature keeps that day's window counts (sealed; exactly what re-living the day reproduces), and
  its curiosity (`curiosity@1`, a self rule under L-SELF) re-lives up to 3 past nights (horizon 28), each for one
  cluster it holds a belief about, receiving that night's **glimpse** (never the word). Only nights it has not yet
  looked at are candidates; in practice, the nights **before it first noticed a cluster**. The re-living compute cost
  becomes nominal; C1 is measured as self-knowledge per re-living.
  - Policies: `lp` (learning progress, the creature's) vs baselines `random`, `maxerr`, `md` (Mattar–Daw gain × need).
    The self's choices never change the body, so the judge re-runs the baselines **on the same life**.
  - L-SELF extended (30/30 mutation cases): curiosity inputs come from its own posteriors and its own looking history;
    its pick equals the rule's output; the relived glimpse equals glimpse@1 on that night's sealed window record; a
    relive-fed posterior has named = None.
- **Campaign seeds** come from seed classes 0–4 (seed % 40): the only ones whose 150 days of beacons are already
  published (`beacons_campaign_v08.json`, 164 rounds, BLS-verified).
