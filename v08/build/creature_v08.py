"""Teich v0.8.0 creature (E8; LAB BUILD, spec v1 + amendments 2026-11-11). v0.7's creature, unchanged except the
declared changes:
  1. BODY: Body8 — handle rows copied from the twist table at (dial, twist); the act particle 1 + j and the window
     particle NP - 1 - j count crossings of handle j's 3 nearest word curves through the day.
  2. MEMORY: per cluster a readable layer and two deep layers (memory_v08, integer); an accepted mention updates them
     and sets the dial (instead of v0.4's +1 step); each night they decay and the dials follow (forgetting).
  3. THE UNREADABLE MEMORY: a mention may carry a SEALED member slot (the Ears' word, never logged publicly); the slots
     that sink into the deep layers move the cluster's pointer, which sets the handle's twist (memory_v08.twist_of).
  4. EACH NIGHT, for up to WORD_CLUSTERS clusters that have a pointer, about the day just lived:
       word@1 ("the word that comes to me", the unconscious act): sealed reason, public outcome + reason hash;
       glimpse@1 (the self's window), posterior@1 (the self's belief), and a forecast of tomorrow's word: all sealed.
     Then memory decays, pointers update, dials and twists are set for the next day.
  4b. RE-LIVING (amendment 2026-11-11, E8b): each night the creature keeps the day's window counts (what re-living
     reproduces; sealed); its curiosity (curiosity@1, a self rule) then re-lives up to RELIVE_BUDGET past nights, each
     for one cluster, and receives that night's glimpse; its posterior updates. The forecast follows all updates.
  5. SEALED ARCHIVE: c.sealed, with its own sequence; each record carries "at" = the public seq when it was made. The
     Seal v2 (seal_v08) commits it. The public log never holds a slot, a twist, an offset or a sealed reason's inputs.
  6. versions read v0.8.k; blob v8 / species teich-v0.8; migrate() from v0.7 (F-1: gentle forgetting, no historic
     pointers, geometry unchanged at migration).
Everything else (Sky, Seal v1 fields, deliberation, think, ask, heart, self v1, Ears interface, laws): v0.7's code.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

import numpy as np

import acts_v08 as A8
import creature_v04 as CR4
import creature_v07 as C7
import genome_v04 as GN
import genome_v08 as G8
import memory_v08 as MV

BLOB_VERSION = 8
SPECIES = "teich-v0.8"
BASE = "0.8"
HERE = Path(__file__).resolve().parent
ORDER = [c["order"] for c in json.loads((HERE / "order_vocab_v08.json").read_text())["clusters"]]
LAWS = json.loads((HERE / "self_laws_v08.json").read_text())
BETA0_MILLI = 200                     # founder 2026-11-10 (tilt dial)
U_REF = MV.UNIT                        # deep strength (u2 + u3) at which the tilt is full
WORD_CLUSTERS = 2
RELIVE_BUDGET = 3                     # F-5: re-livings per night
RELIVE_HORIZON = 28                   # nights back the snapshots reach
CURIOSITY = "lp"                      # the creature's policy; the baselines are re-run by the judge on the same life


def canon(x):
    return json.dumps(x, sort_keys=True, separators=(",", ":"))


class LivingBody(G8.Body8):
    """Body8 that keeps the day's word counts of its designated particles."""
    def __init__(self):
        super().__init__()
        self.acc_act = np.zeros((self.g, 3), np.int64); self.acc_win = np.zeros((self.g, 3), np.int64)

    def run(self, pc, P, V, ticks):
        out = super().run(pc, P, V, ticks)
        self.acc_act += self.last_words["act_words"]; self.acc_win += self.last_words["win_words"]
        return out


class Creature8(C7.Creature7):

    # ------------------------------------------------------------------ sealed archive
    def _seal_rec(self, kind, rec):
        self.sseq += 1
        r = {"seq": self.sseq, "at": int(self.seq), "kind": kind, **rec}
        self.sealed.append(r)
        return r

    def ack_sealed(self, sseq_through: int):
        self.sealed = [r for r in self.sealed if r["seq"] > sseq_through]

    # ------------------------------------------------------------------ hearing: slots ride sealed
    def present(self, proposals, conversation: str, organ: str):
        clean = []
        for p in proposals:
            q = dict(p); s = q.pop("slot", None)
            if s is not None:
                self.pending_slots[canon([conversation, q["text_sha256"], int(q["cluster"])])] = int(s)
            clean.append(q)
        return super().present(clean, conversation, organ)

    def hear(self, cluster: int, sign: int, provenance: dict):
        prov = {**provenance, "tick": int(self.n)}
        if not {"speaker", "conversation", "text_sha256"} <= set(prov):
            raise ValueError("a mention without full provenance cannot touch memory")
        day = self.n // GN.DAY
        self._new_day(day)
        j = int(cluster); region = int(GN.REGION_OF[j])
        heart_ok, heart_why = self.heart.event(region, sign, prov["conversation"], day)
        key = (prov["conversation"], j)
        slot = self.pending_slots.pop(canon([prov["conversation"], prov["text_sha256"], j]), None)
        if any(f["cluster"] == j for f in self.frozen):
            why = "refused: committed"
        elif key in self.mind_steps:
            why = "refused: one step per cluster per conversation"
        elif self.speed_used >= CR4.CAP:
            why = "refused: daily speed limit"
        else:
            why = "accepted"
            self.mem_u[j] = MV.mention(self.mem_u[j])
            n_new = MV.dial(self.mem_u[j])
            if n_new != int(self.body.n[j]):
                self.body.set_dial(j, n_new)                  # the twist (and its label offset) moves only at night
            self.mind_steps.add(key); self.speed_used += 1; self.win_changed[j] = True
            if slot is not None and 0 <= slot < len(ORDER[j]):
                self.today_slots.setdefault(str(j), []).append(slot - len(ORDER[j]) // 2)      # member index -> slot p
                self._seal_rec("slot", {"cluster": j, "slot": int(slot)})
        self.today.append({"cluster": j, "why": why})
        self._emit("heard", {"cluster": j, "mind": why, "region": GN.REGIONS[region], "sign": int(np.sign(sign)),
                             "heart": heart_why, **prov})
        return heart_ok, why == "accepted"

    # ------------------------------------------------------------------ the night
    def _word_clusters(self):
        live = [j for j in range(self.body.g) if self.mem_w[j] > 0]
        if not live:
            return []
        a = max(live, key=lambda j: (self.mem_u[j][0], -j))
        b = max(live, key=lambda j: (self.mem_w[j], -j))
        return [a] if a == b else [a, b][:WORD_CLUSTERS]

    def _near_slots(self, j):
        m = len(ORDER[j]); K = int(self.mem_K[j]); out = []
        for r in (-1, 0, 1):
            i = MV.slot_of_word_curve(r, K) + m // 2
            out.append(i if 0 <= i < m else -1)
        return out

    def _unreadable_night(self, night):
        self._keep_window(night)
        words = []
        for j in self._word_clusters():
            words.append({"cluster": j})
            m = len(ORDER[j]); slots = self._near_slots(j)
            deep = self.mem_u[j][1] + self.mem_u[j][2]
            beta = BETA0_MILLI * min(U_REF, deep) // U_REF
            pj = 1 + j
            dice = int.from_bytes(hashlib.sha256(self.P[pj].tobytes() + self.V[pj].tobytes()).digest()[:4], "big")
            inp = {"members": m, "near_counts": [int(x) for x in self.body.acc_act[j]], "near_slots": slots,
                   "beta_milli": int(beta), "dice": dice}
            self.v8_act += 1; aid = self.v8_act
            reason = self._seal_rec("reason", {"act_id": aid, "rule": "word@1", "cluster": j, "night": night, "inputs": inp})
            named = A8.word_1(inp)
            self._emit("reason-commit", {"act_id": aid, "rule": "word@1", "cluster": j,
                                         "sha256": hashlib.sha256(canon(reason).encode()).hexdigest()})
            self._emit("act", {"act_id": aid, "act_type": "word", "cluster": j, "night": night, "act": named,
                               "word": ORDER[j][named]})
            g = A8.glimpse_1({"members": m, "near_counts": [int(x) for x in self.body.acc_win[j]], "near_slots": slots})
            self._seal_rec("act", {"act_type": "glimpse", "cluster": j, "night": night, "act": g})
            prior = self.post.get(str(j), [0] * m)
            pin = {"prior": prior, "named": named, "glimpse": g, "law_act": LAWS["law_act"],
                   "law_glimpse": LAWS["law_glimpse"], "members": m}
            self._seal_rec("reason", {"rule": "posterior@1", "cluster": j, "night": night, "inputs": pin})
            post = A8.posterior_1(pin); self.post[str(j)] = post
            self._seal_rec("act", {"act_type": "posterior", "cluster": j, "night": night, "act": post})
            self.looked.setdefault(str(j), []).append(night); self.named.setdefault(str(j), []).append(night)
            self.tops.setdefault(str(j), []).append(A8.top_milli(post))
        self._relive_night(night)
        for j in sorted(int(x) for x in self.post):
            if any(r["cluster"] == j for r in words):
                self._seal_rec("forecast", {"cluster": j, "for_night": night + 1,
                                            "probs_milli": forecast(self.post[str(j)], LAWS["law_act"])})

    def _keep_window(self, night):
        """Tonight's window counts of every handle and its label offsets: what re-living this day reproduces (sealed)."""
        rec = {"counts": [[int(x) for x in row] for row in self.body.acc_win], "K": [int(k) for k in self.mem_K]}
        self._seal_rec("window", {"night": night, **rec})
        self.past_win[str(night)] = rec
        for k in [k for k in self.past_win if int(k) <= night - RELIVE_HORIZON]:
            del self.past_win[k]
        keep = night - RELIVE_HORIZON - 7
        for book in (self.looked, self.named):
            for j in book:
                book[j] = [d for d in book[j] if d > keep]

    def _relive_night(self, night):
        """Curiosity: up to RELIVE_BUDGET re-livings, each one past night for one cluster it holds a belief about.
        Re-living returns that night's glimpse of the cluster (the window as the day reproduces it), never the word."""
        for k in range(RELIVE_BUDGET):
            js = sorted(int(x) for x in self.post)
            lo = max(0, night - RELIVE_HORIZON + 1)
            cand = [[j, [d for d in range(lo, night + 1) if d not in self.looked.get(str(j), [])
                         and str(d) in self.past_win]] for j in js]
            cand = [x for x in cand if x[1]]
            inp = {"candidates": cand, "tops": [[x[0], list(self.tops.get(str(x[0]), []))] for x in cand],
                   "named_recent": [sum(1 for d in self.named.get(str(x[0]), []) if d > night - 7) for x in cand],
                   "policy": CURIOSITY,
                   "coin": int.from_bytes(hashlib.sha256(f"relive-{night}-{k}".encode()).digest()[:4], "big")}
            self._seal_rec("reason", {"rule": "curiosity@1", "night": night, "pick": k, "inputs": inp})
            pick = A8.curiosity_1(inp)
            self._seal_rec("act", {"act_type": "relive", "night": night, "pick": k, "act": pick})
            if pick is None:
                return
            j, d = pick; w = self.past_win[str(d)]; m = len(ORDER[j])
            slots = []
            for r in (-1, 0, 1):
                i = MV.slot_of_word_curve(r, w["K"][j]) + m // 2
                slots.append(i if 0 <= i < m else -1)
            g = A8.glimpse_1({"members": m, "near_counts": w["counts"][j], "near_slots": slots})
            self._seal_rec("act", {"act_type": "glimpse", "cluster": j, "night": d, "relived_on": night, "act": g})
            self.looked.setdefault(str(j), []).append(d)
            pin = {"prior": self.post[str(j)], "named": None, "glimpse": g, "law_act": LAWS["law_act"],
                   "law_glimpse": LAWS["law_glimpse"], "members": m}
            self._seal_rec("reason", {"rule": "posterior@1", "cluster": j, "night": night, "source": "relive", "inputs": pin})
            post = A8.posterior_1(pin); self.post[str(j)] = post
            self._seal_rec("act", {"act_type": "posterior", "cluster": j, "night": night, "act": post})
            self.tops.setdefault(str(j), []).append(A8.top_milli(post))

    def _memory_night(self):
        for j in range(self.body.g):
            before = self.mem_u[j][1] + self.mem_u[j][2]
            self.mem_u[j] = MV.night(self.mem_u[j])
            du = self.mem_u[j][1] + self.mem_u[j][2] - before
            self.mem_tau[j], self.mem_w[j] = MV.pointer_night(self.mem_tau[j], self.mem_w[j], du,
                                                               self.today_slots.get(str(j), []))
            n_new = MV.dial(self.mem_u[j]); K, q = MV.twist_of(self.mem_tau[j], self.mem_w[j], n_new)
            if n_new != int(self.body.n[j]) or q != int(self.body.q[j]) or K != self.mem_K[j]:
                if n_new != int(self.body.n[j]):
                    self.win_changed[j] = True
                self.body.set_dial(j, n_new); self.body.set_twist(j, q); self.mem_K[j] = K
        self.today_slots = {}

    def _close_window(self):
        entry = super()._close_window()
        night = self.n // GN.DAY - 1
        self._unreadable_night(night)
        self._memory_night()
        self.body.acc_act[:] = 0; self.body.acc_win[:] = 0
        return entry


def forecast(post, law_act):
    """Tomorrow's named word: P(w) = sum_p P(p | belief) P(w | p), in integer milli-probabilities (exp via the posterior's
    integer milli-nats, normalised; deterministic integer arithmetic)."""
    m = len(post); R = (len(law_act) - 1) // 2
    wp = [A8._weight(-x, 1) for x in post]                                       # exp(post): milli-nats x 1/1000
    wl = [A8._weight(-x, 1) for x in law_act]
    num = [0] * m
    for p in range(m):
        for w in range(m):
            num[w] += wp[p] * wl[max(-R, min(R, w - p)) + R]
    tot = sum(num) or 1
    return [x * 1000 // tot for x in num]


# ---------------------------------------------------------------------- state
def _v8_init(c, dials):
    g = len(dials)
    c.mem_u = [[MV.to_units(MV.Fr(int(n), 4))] * 3 for n in dials]              # F-1: u1 = u2 = u3 = dial/4
    c.mem_tau = [0] * g; c.mem_w = [0] * g; c.mem_K = [0] * g
    c.today_slots = {}; c.pending_slots = {}; c.post = {}
    c.sealed = []; c.sseq = 0; c.v8_act = 0
    c.past_win = {}; c.looked = {}; c.named = {}; c.tops = {}


def _as8(c, v8=None):
    """Swap in the living twist body (same dials; twists from state) and the v0.8 state."""
    dials = [int(x) for x in c.body.n]
    body = LivingBody()
    c.__class__ = Creature8
    if v8 is None:
        _v8_init(c, dials); qs = [0] * len(dials); acc = None
    else:
        c.mem_u = v8["mem_u"]; c.mem_tau = v8["tau"]; c.mem_w = v8["w"]; c.mem_K = v8["K"]
        c.today_slots = v8["today_slots"]; c.pending_slots = v8["pending_slots"]; c.post = v8["post"]
        c.sealed = v8["sealed"]; c.sseq = v8["sseq"]; c.v8_act = v8["v8_act"]; qs = v8["q"]; acc = v8["acc"]
        c.past_win = v8["past_win"]; c.looked = v8["looked"]; c.named = v8["named"]; c.tops = v8["tops"]
    for j, n in enumerate(dials):
        if n or qs[j]:
            body.set_dial(j, n); body.set_twist(j, int(qs[j]))
    if acc:
        body.acc_act = np.array(acc["act"], np.int64); body.acc_win = np.array(acc["win"], np.int64)
    c.body = body
    return c


def birth(seed: int, t0: float, identity: str = "lab") -> Creature8:
    """LAB ONLY (twin lives). The real creature is never born as v0.8: it is migrated (migrate)."""
    c = _as8(C7.birth(seed, t0, identity))
    c.growth.update(version=f"{BASE}.0", base=BASE)
    return c


def dump_state(c: Creature8, with_outbox=True) -> str:
    d = json.loads(C7.dump_state(c, with_outbox))
    d["v"], d["species"] = BLOB_VERSION, SPECIES
    d["twist_sha256"] = G8.TW_SHA
    d["v08"] = {"mem_u": c.mem_u, "tau": c.mem_tau, "w": c.mem_w, "K": c.mem_K, "q": [int(x) for x in c.body.q],
                "today_slots": c.today_slots, "pending_slots": c.pending_slots, "post": c.post,
                "sealed": c.sealed if with_outbox else [], "sseq": c.sseq, "v8_act": c.v8_act,
                "past_win": c.past_win, "looked": c.looked, "named": c.named, "tops": c.tops,
                "acc": {"act": c.body.acc_act.tolist(), "win": c.body.acc_win.tolist()}}
    return json.dumps(d, sort_keys=True)


def load_state(blob: str) -> Creature8:
    d = json.loads(blob)
    if d.get("v") != BLOB_VERSION or d.get("species") != SPECIES:
        raise ValueError(f"blob {d.get('species')} v{d.get('v')} is not {SPECIES} v{BLOB_VERSION}; refusing to load")
    if d.get("twist_sha256") != G8.TW_SHA:
        raise ValueError("blob was lived under a different twist table; refusing to load")
    v8 = d.pop("v08"); d.pop("twist_sha256")
    d["v"], d["species"] = C7.BLOB_VERSION, C7.SPECIES
    return _as8(C7.load_state(json.dumps(d, sort_keys=True)), v8)


def migrate(blob_v07: str, change: dict) -> str:
    """The one lawful way v0.7 becomes v0.8 (contract §3). change = {"spec_sha256", "anchor", "verdict_sha256"}.
    F-1: forgetting begins gently (u1 = u2 = u3 = dial/4); no historic pointers (the log never held words); every
    twist 0, every dial unchanged: the geometry at migration is v0.7's exactly."""
    c = C7.load_state(blob_v07)
    g = c.growth
    if g["proposal"] is not None:
        raise ValueError("a growth proposal is pending: no amendment until the founder has decided it")
    if not g["version"].startswith("0.7."):
        raise ValueError(f"migrate() takes a v0.7 creature, not v{g['version']}")
    doc = {"type": "genome-amendment", "from_version": g["version"], "to_version": f"{BASE}.0",
           "state_before_sha256": hashlib.sha256(blob_v07.encode()).hexdigest(), **change}
    a_sha = hashlib.sha256(json.dumps(doc, sort_keys=True).encode()).hexdigest()
    prev = g["identity"]; ident = hashlib.sha256((prev + a_sha).encode()).hexdigest()
    c = _as8(c)
    g.update(version=f"{BASE}.0", base=BASE, identity=ident)
    g.setdefault("amendments", []).append({"version": f"{BASE}.0", "amendment_sha": a_sha, "identity": ident})
    c._emit("genome-amendment", {"amendment": doc, "amendment_sha": a_sha, "prev_identity": prev, "identity": ident})
    return dump_state(c)
