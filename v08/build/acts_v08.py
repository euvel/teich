"""Teich v0.8 — rules of the unreadable memory and of the self (E5; LAB BUILD, spec v1 + amendments 2026-11-11).
Pure functions: each sees ONLY its logged inputs (law L-CL, as acts_v06). Integer arithmetic only (no floats), so every
receipt replays bit for bit on any machine.

word@1  "the word that comes to me" — a BODY act (the unconscious), not the self's. Its reason is SEALED (spec v1
        amendment: public log carries only its hash and the act's outcome). Every member word stays possible (design
        rule 1: the support never depends on the pointer); the 3 nearest words use their measured crossing counts, every
        other word a stand-in equal to the largest of the three (far words are really longer still); ties never depend
        on the pointer (design rule 2): the draw uses lawful dice d in [0, DICE) over integer weights.
glimpse@1  the self's window: the least-crossed word under the same stand-in rule (None if the window crossed no word
        that night: nothing seen); ties -> lowest member index (pointer-
        independent). Its record is SEALED; only the self receives its outcome.
posterior@1  the self's belief about a cluster's pointer slot: integer log-likelihood update from its OWN inputs only
        (law L-SELF): the word it named, its glimpse, and its frozen laws. Never the record log, twists, offsets, slots.
"""
from __future__ import annotations

DICE = 1 << 32              # lawful dice resolution (the dice value is a read-out of the body, as v0.6's deliberation)
EXP_SCALE = 1 << 20         # integer weights: w = floor(EXP_SCALE * 2^(-beta_milli * excess / 1000 / LN2-free table))


def _weight(excess, beta_milli):
    """Integer weight for a word whose count exceeds the minimum by `excess`, at tilt beta = beta_milli/1000.
    w = round(EXP_SCALE * exp(-beta * excess)) via an exact integer recurrence on a frozen 2^-k/1024 table."""
    # exp(-x) = 2^(-x / ln 2); ln 2 ~ 0.693147... as the rational 1024/1477 (error 3e-5, frozen)
    num = beta_milli * excess * 1477                      # x/ln2 * 1024 * 1000
    k, frac = divmod(num, 1024 * 1000)                    # whole halvings, then a frozen fractional step
    w = EXP_SCALE >> min(k, 62)
    # fractional part: 2^(-f), f = frac / 1024000, by a frozen 16-step table (integer, monotone)
    steps = frac * 16 // (1024 * 1000)
    for _ in range(steps):
        w = w * 62757 // 65536                            # 2^(-1/16) ~ 62757/65536
    return w


def word_1(inp):
    """inputs: members m (int), near_counts [c_-1, c_0, c_1] (the 3 nearest words' crossings), near_slots [3 member
    indices of those words, or -1 if outside 0..m-1], beta_milli (int), dice (int in [0, DICE)).
    act: the member index named."""
    m, c, slots, b, d = inp["members"], inp["near_counts"], inp["near_slots"], inp["beta_milli"], inp["dice"]
    stand = max(c)
    counts = [stand] * m
    for cnt, s in zip(c, slots):
        if 0 <= s < m:
            counts[s] = cnt
    lo = min(counts)
    w = [max(1, _weight(x - lo, b)) for x in counts]      # every word >= 1: never impossible (design rule 1)
    t = d * sum(w) // DICE                                # inverse-CDF on integer weights, member order (design rule 2)
    acc = 0
    for i, wi in enumerate(w):
        acc += wi
        if t < acc:
            return i
    return m - 1


def glimpse_1(inp):
    """inputs: members m, near_counts [3], near_slots [3].  act: the least-crossed member (stand-in rule); ties -> lowest
    member index (never toward the pointer)."""
    m, c, slots = inp["members"], inp["near_counts"], inp["near_slots"]
    if not any(c):                                        # the window crossed none of the words: nothing seen tonight
        return None
    counts = [max(c)] * m
    for cnt, s in zip(c, slots):
        if 0 <= s < m:
            counts[s] = cnt
    return min(range(m), key=lambda i: (counts[i], i))


def posterior_1(inp):
    """The self's update. inputs: prior [log-likelihood per slot hypothesis, integer milli-nats], named (member index or
    None), glimpse (member index or None), law_act [[milli-nats: offset -> logP]], law_glimpse [...], members m.
    Laws are indexed by offset = observed member - hypothesised pointer, clipped to the law's range.
    act: the new log-likelihood vector (integers)."""
    prior, m = inp["prior"], inp["members"]
    la, lg = inp["law_act"], inp["law_glimpse"]
    R = (len(la) - 1) // 2
    out = list(prior)
    for p in range(m):
        if inp["named"] is not None:
            out[p] += la[max(-R, min(R, inp["named"] - p)) + R]
        if inp["glimpse"] is not None:
            out[p] += lg[max(-R, min(R, inp["glimpse"] - p)) + R]
    top = max(out)
    return [x - top for x in out]


def top_milli(post):
    """The belief's top mass in milli-probability (integer; post = milli-nats with max 0)."""
    w = [_weight(-x, 1) for x in post]
    return max(w) * 1000 // (sum(w) or 1)


def curiosity_1(inp):
    """The self chooses ONE past night to re-live for ONE cluster (amendment 2026-11-11, E8b). A SELF rule (law L-SELF).
    inputs (lists in one cluster order): candidates [[j, [nights it has not yet looked at, within the horizon]], ...],
    tops [[j, [its belief's top mass after each update]], ...], named_recent [times it named j in the last 7 nights],
    policy ("lp" = learning progress, its curiosity; "random", "maxerr", "md" = Mattar-Daw gain x need: baselines),
    coin (a pointer-independent integer, used only by "random").
    act: [j, night] (the most recent candidate night of the chosen cluster), or None (nothing left to re-live).
    lp: the rise of its top mass over its last 3 updates (a cluster never updated twice scores 1000: untried)."""
    c = inp["candidates"]
    if not c:
        return None
    t = inp["tops"]
    nr = inp["named_recent"]
    pol = inp["policy"]
    k = len(c)
    if pol == "random":
        i = inp["coin"] % k
    else:
        sc = []
        for x in range(k):
            h = t[x][1]
            top = h[-1] if h else 0
            if pol == "lp":
                s = h[-1] - h[max(0, len(h) - 4)] if len(h) >= 2 else 1000
            elif pol == "maxerr":
                s = 1000 - top
            else:
                s = (1000 - top) * (1 + nr[x])
            sc = sc + [s]
        i = max(range(k), key=lambda y: (sc[y], -c[y][0]))
    return [c[i][0], max(c[i][1])]


RULES = {"word@1": word_1, "glimpse@1": glimpse_1, "posterior@1": posterior_1, "curiosity@1": curiosity_1}
SEALED_RULES = {"word@1", "glimpse@1"}                    # their reasons go to the sealed archive (public: hash only)
SELF_RULES = {"posterior@1", "curiosity@1"}                              # bound by law L-SELF
SELF_INPUT_KEYS = {"prior", "named", "glimpse", "law_act", "law_glimpse", "members",
                   "candidates", "tops", "named_recent", "policy", "coin"}
POLICIES = ("lp", "random", "maxerr", "md")
