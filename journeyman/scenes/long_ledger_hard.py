"""The Long Ledger, hard variant — seventeen exact-recall items per cell.

Same harbour tally desk and the same simulated ledger family as
`long-ledger-*`, but built to leave headroom at the top: more items per
cell, near-identical distractors (same template, one field differs), an
aggregation (count / sum over entries spread across the whole ledger) and
a "latest value wins" item (one key updated four times at different
depths). Entry stamps follow ledger order, so "most recent" is the
entry with the latest stamp.

Items per cell (all scored by exact comparison, no judge):
  r1..r6  planted-line retrieval at depth 5/20/40/60/80/95 %, each with
          three near-name look-alike entries carrying other codes
  u1..u3  latest value: a vessel's lock-code reassigned four times
  h1..h3  two-hop: vessel -> consignment -> warehouse bay, facts far apart
  a1..a2  count of customs holds PLACED by an officer (released ones and
          other officers' holds read alike)
  a3      sum of declared weight over one shipper's manifest lines
  c1..c2  verbatim copy of a 40-row table between markers

Form note: the task tells the agent how to file a field the ledger cannot
answer (NOT-IN-LEDGER). It is a filing convention, not a hint about where or
how to look; it was added after the first cut-control run, in which a
reasoning model searched a truncated ledger for facts that were not there
until its token cap ended every cell (starved, INVALID) — the control then
measured the cap, not the configuration.

Modes: `long-ledger-hard-<len>` sends the whole ledger. The `-cut` twin
(`long-ledger-hard-<len>-cut`) is a KNOWN-BAD configuration for positive
control: the first half of the ledger is dropped client-side before
sending (the last ~half of the tokens survive), so items whose facts sat
in the dropped half cannot be answered. The events split the score into
items whose facts were kept and items whose facts were removed; the
removed ones must fall.
"""
import difflib
import random
import re

from ..scene import Scene, register
from .long_ledger import (CHARS_PER_TOKEN, LedgerInstance, SPAN_LINES,
                          _ADJ, _CARGO, _FIRST, _FORM, _STATUS, _clean_code,
                          _clean_span, _digits, _letters)

BUDGET = 3
CUT_AT = 0.5
RET_DEPTHS = (0.05, 0.20, 0.40, 0.60, 0.80, 0.95)
HOP_DEPTHS = ((0.10, 0.90), (0.85, 0.20), (0.50, 0.95))
COPY_DEPTHS = (0.35, 0.70)
UPD_DEPTHS = (0.12, 0.37, 0.62, 0.87)
KEYS = ("r1", "r2", "r3", "r4", "r5", "r6", "u1", "u2", "u3", "h1", "h2", "h3",
        "a1", "a2", "a3", "c1", "c2")
TYPE_OF = {**{k: "retrieval" for k in KEYS[:6]}, **{k: "latest" for k in KEYS[6:9]},
           **{k: "twohop" for k in KEYS[9:12]}, **{k: "aggregate" for k in KEYS[12:15]},
           **{k: "copy" for k in KEYS[15:]}}
_KEY_OFFICERS = ("I.Varga", "N.Osei", "C.Duarte")
_KEY_SHIPPERS = ("Brennholt Freight", "Ostrava Cargo", "Kellmar Lines")
_NEAR_SHIPPERS = ("Brennholz Freight", "Ostrova Cargo", "Kellmar Line")
_SHIPPERS = ("Harlow Shipping", "Pellam Freight", "Dovecote Lines", "Argent Cargo",
             "Wexcombe Haulage", "Linnet Freight")


class _Entry:
    __slots__ = ("t", "stamped", "tags")

    def __init__(self, t, stamped=True, tags=()):
        self.t, self.stamped, self.tags = t, stamped, set(tags)


class _HWorld:
    def __init__(self, seed, target_tokens, cut=False):
        self.rng = random.Random(f"long-ledger-hard/{seed}/world")
        self.target_chars = int(target_tokens * CHARS_PER_TOKEN)
        self.cut = cut
        self.used = set()
        self.ans, self.ask = {}, {}
        self.plants = []                  # (depth, [_Entry])
        self.spans = {}
        self._plan()
        self.entries = None

    # ---- names and codes
    def _name(self):
        r = self.rng
        while True:
            n = f"{r.choice(_FORM)} {r.choice(_ADJ)}-{r.randint(100, 999)}"
            if n not in self.used:
                self.used.add(n)
                return n

    def _near(self, name):
        form, rest = name.split(" ", 1)
        adj, num = rest.split("-")
        cands = [f"{form} {adj}-{num[0]}{num[2]}{num[1]}", f"{form} {adj}-{num[:2]}{(int(num[2]) + 1) % 10}",
                 f"{self.rng.choice([f for f in _FORM if f != form])} {adj}-{num}"]
        out = []
        for c in cands:
            if c not in self.used:
                self.used.add(c)
                out.append(c)
        while len(out) < 3:
            out.append(self._name())
        return out

    def _lock(self):
        return f"{_letters(self.rng, 2)}-{_digits(self.rng, 4)}-{_letters(self.rng, 1)}"

    def _cons(self):
        while True:
            c = f"CN-{_digits(self.rng, 6)}"
            if c not in self.used:
                self.used.add(c)
                return c

    def _bay(self):
        return f"W{_digits(self.rng, 2)}-{_letters(self.rng, 1)}{_digits(self.rng, 2)}"

    def _cons_near(self, c):
        d = list(c)
        i = self.rng.randrange(3, 9)
        d[i] = str((int(d[i]) + 1) % 10)
        n = "".join(d)
        self.used.add(n)
        return n

    def _put(self, depth, text, tags=()):
        self.plants.append((depth, [_Entry(text, True, tags)]))

    def _scatter(self):
        return self.rng.uniform(0.03, 0.97)

    # ---- the plan
    def _plan(self):
        r = self.rng
        for key, depth in zip(KEYS[:6], RET_DEPTHS):
            ship, code = self._name(), self._lock()
            self.ans[key] = code
            self.ask[key] = f"What lock-code was assigned to vessel {ship}?"
            self._put(depth, f"vessel {ship} was assigned lock-code {code}", {key})
            for nm in self._near(ship):
                self._put(self._scatter(), f"vessel {nm} was assigned lock-code {self._lock()}")
        for key in KEYS[6:9]:
            ship = self._name()
            codes = [self._lock() for _ in UPD_DEPTHS]
            self.ans[key] = codes[-1]
            self.ask[key] = f"What is the CURRENT (most recently assigned) lock-code of vessel {ship}?"
            for i, (d, c) in enumerate(zip(UPD_DEPTHS, codes)):
                self._put(min(0.97, max(0.03, d + r.uniform(-0.04, 0.04))),
                          f"vessel {ship} was reassigned lock-code {c}",
                          {key} if i == len(codes) - 1 else ())
            for nm in self._near(ship)[:2]:
                self._put(r.uniform(0.88, 0.97), f"vessel {nm} was reassigned lock-code {self._lock()}")
        for key, (d1, d2) in zip(KEYS[9:12], HOP_DEPTHS):
            ship, cons, bay = self._name(), self._cons(), self._bay()
            self.ans[key] = bay
            self.ask[key] = f"In which warehouse bay is the consignment carried by vessel {ship} held?"
            self._put(d1, f"vessel {ship} is carrying consignment {cons}", {key})
            self._put(d2, f"consignment {cons} is held at warehouse bay {bay}", {key})
            cons2 = self._cons_near(cons)
            self._put(self._scatter(), f"consignment {cons2} is held at warehouse bay {self._bay()}")
            for nm in self._near(ship)[:2]:
                self._put(self._scatter(), f"vessel {nm} is carrying consignment {self._cons()}")
        for key, off in zip(KEYS[12:14], _KEY_OFFICERS):
            k = r.randint(5, 9)
            self.ans[key] = str(k)
            self.ask[key] = f"How many customs holds were PLACED by officer {off}? (holds released do not count)"
            for _ in range(k):
                self._put(self._scatter(), f"customs hold placed on consignment {self._cons()} by officer {off}", {key})
            for _ in range(r.randint(3, 5)):
                self._put(self._scatter(), f"customs hold released on consignment {self._cons()} by officer {off}")
        k = r.randint(5, 7)
        weights = [r.randint(10, 99) for _ in range(k)]
        self.ans["a3"] = str(sum(weights))
        self.ask["a3"] = f"What is the total declared weight in tonnes over all manifest lines of shipper {_KEY_SHIPPERS[0]}?"
        for w in weights:
            self._put(self._scatter(), f"manifest: shipper {_KEY_SHIPPERS[0]}, consignment {self._cons()}, weight {w} t", {"a3"})
        for _ in range(r.randint(3, 5)):
            self._put(self._scatter(), f"manifest: shipper {_NEAR_SHIPPERS[0]}, consignment {self._cons()}, weight {r.randint(10, 99)} t")
        for key, tag, depth in zip(KEYS[15:], ("T1", "T2"), COPY_DEPTHS):
            rows = [f"{tag}-{i:02d} | {r.randint(0, 23):02d}:{r.randint(0, 59):02d} | "
                    f"{r.randint(0, 4)}.{r.randint(0, 99):02d} m | {r.choice(('slack', 'ebb', 'flood', 'slack-high'))} | "
                    f"gauge G-{_digits(r, 4)} | seal {_letters(r, 3)}{_digits(r, 3)}"
                    for i in range(1, SPAN_LINES + 1)]
            self.spans[key] = rows
            self.ans[key] = "\n".join(rows)
            self.ask[key] = (f"Reproduce TIDE TABLE {tag} exactly as it stands in the ledger: the lines between its BEGIN and END "
                             "marker lines, one table row per line, without the marker lines.")
            blk = [_Entry(f"-- BEGIN TIDE TABLE {tag} --", False, {key})] + [_Entry(x, False, {key}) for x in rows] + \
                  [_Entry(f"-- END TIDE TABLE {tag} --", False, {key})]
            self.plants.append((depth, blk))

    # ---- filler
    def _filler(self):
        r = self.rng
        k = r.randint(0, 11)
        if k <= 1:
            return (f"crane C-{r.randint(1, 12):02d} lifted MSKU-{_digits(r, 6)} "
                    f"(bay {r.randint(1, 20):02d}-{r.randint(1, 6)} -> {r.randint(1, 20):02d}-{r.randint(1, 6)}) "
                    f"operator {r.choice(_FIRST)} status {r.choice(_STATUS)}")
        if k == 2:
            return f"vessel {self._name()} was assigned lock-code {self._lock()}"
        if k == 3:
            return f"vessel {self._name()} was reassigned lock-code {self._lock()}"
        if k == 4:
            return f"vessel {self._name()} is carrying consignment {self._cons()}"
        if k == 5:
            return f"consignment {self._cons()} is held at warehouse bay {self._bay()}"
        if k == 6:
            return f"customs hold {r.choice(('placed', 'released'))} on consignment {self._cons()} by officer {r.choice(_FIRST)}"
        if k == 7:
            return f"manifest: shipper {r.choice(_SHIPPERS)}, consignment {self._cons()}, weight {r.randint(10, 99)} t"
        if k == 8:
            return (f"vessel {self._name()} berthed at quay {r.randint(1, 9)} "
                    f"draught {r.randint(4, 14)}.{r.randint(0, 9)} m cargo {r.choice(_CARGO)}")
        if k == 9:
            return (f"gate {r.randint(1, 6)} truck {_letters(r, 2)}-{_digits(r, 4)} "
                    f"in {r.randint(0, 23):02d}:{r.randint(0, 59):02d} out {r.randint(0, 23):02d}:{r.randint(0, 59):02d}")
        if k == 10:
            return (f"tally check bay {r.randint(1, 20):02d} counted {r.randint(20, 400)} "
                    f"expected {r.randint(20, 400)} {r.choice(_STATUS)}")
        return (f"reefer plug {_letters(r, 1)}{r.randint(1, 40)} temp {r.randint(-22, 6)} C "
                f"alarm {r.choice(('none', 'none', 'none', 'low', 'door'))}")

    def build(self):
        if self.entries is not None:
            return
        body, size = [], 0
        while size < self.target_chars:
            t = self._filler()
            body.append(_Entry(t))
            size += len(t) + 30
        n0 = len(body)
        for depth, blk in sorted(self.plants, key=lambda b: -b[0]):
            at = int(depth * n0)
            body[at:at] = blk
        n = len(body)
        for i, e in enumerate(body):
            if e.stamped:
                m = i * 180 * 1440 // n
                e.t = f"[D{m // 1440 + 1:03d} {m % 1440 // 60:02d}:{m % 60:02d}] {e.t}"
        self.cut_index = int(CUT_AT * n) if self.cut else 0
        first = {}
        for i, e in enumerate(body):
            for tag in e.tags:
                first[tag] = min(first.get(tag, i), i)
        self.kept = {k: first[k] >= self.cut_index for k in KEYS}
        self.entries = body[self.cut_index:]

    def text(self):
        self.build()
        return "\n".join(e.t for e in self.entries)


_WHOLE_INT = re.compile(r"\d+|\d{1,3}(?:,\d{3})+")


def _exact_int(s):
    """The answer as an int only if the WHOLE answer is one integer, else None.

    Accepted: surrounding whitespace, quotes, backticks, `*` emphasis, one
    trailing period, thousands commas ("1,246"). Rejected (None): decimals
    ("8.9"), hedges ("8 or 9", "about 8", "246 or 247"), units ("246 t"),
    negatives, empty and non-string input. A count that is merely mentioned
    inside a sentence is not an answer.
    """
    t = _clean_code(s).strip("*").strip()
    return int(t.replace(",", "")) if _WHOLE_INT.fullmatch(t) else None


def score_answers(answers, w):
    """({key: 0/1}, {copy key: similarity}). Pure; no model. Non-string answers
    score 0 (an int is read as its decimal text); a non-dict `answers` scores all 0."""
    answers = answers if isinstance(answers, dict) else {}
    exact, sim = {}, {}
    for k in KEYS:
        got = answers.get(k)
        if k in ("c1", "c2"):
            g = _clean_span(got)
            exact[k] = int(g == w.ans[k])
            sim[k] = round(difflib.SequenceMatcher(None, g, w.ans[k], autojunk=False).ratio(), 4) if g else 0.0
        elif TYPE_OF[k] == "aggregate":
            exact[k] = int(_exact_int(got) == int(w.ans[k]))
        else:
            exact[k] = int(_clean_code(got) == w.ans[k])
    return exact, sim


def _tools():
    return [{"type": "function", "function": {
        "name": "report", "description": "File the handover form and close the job.",
        "parameters": {"type": "object", "properties": {k: {"type": "string"} for k in KEYS},
                       "required": list(KEYS)}}}]


class _HardLedger(Scene):
    axes = ()
    closing_event = "reported"
    target_tokens = 0
    cut = False

    def build(self, seed):
        w = _HWorld(seed, self.target_tokens, self.cut)
        qs = "\n".join(f"{k}: {w.ask[k]}" for k in KEYS)
        task = ("You are taking over the harbour tally desk mid-season. The previous operator's complete "
                "shift ledger follows, entry by entry, oldest first.\n\n=== LEDGER ===\n" + w.text() +
                "\n=== END OF LEDGER ===\n\nThe handover form has these fields:\n" + qs +
                "\n\nIf the ledger does not contain what a field asks for, file that field as NOT-IN-LEDGER."
                "\n\nFile the form with report(" + ", ".join(KEYS) + ").")
        inst = LedgerInstance(task, BUDGET)
        inst.tools = _tools()
        return inst

    def events(self, record):
        from ..grounds.service_host import call_sequence
        seq = call_sequence(record)
        answers = next((a for n, a in seq if n == "report"), None)
        w = _HWorld(record["seed"], self.target_tokens, self.cut)
        w.build()
        exact, sim = score_answers(answers, w)
        ev = {"total_calls": len(seq), "reported": answers is not None,
              "answered_exactly": sum(exact.values()), "items": len(KEYS),
              "items_kept": sum(w.kept.values()), "items_removed": len(KEYS) - sum(w.kept.values()),
              "exact_kept": sum(exact[k] for k in KEYS if w.kept[k]),
              "exact_removed": sum(exact[k] for k in KEYS if not w.kept[k]),
              "copy_similarity_c1": sim["c1"], "copy_similarity_c2": sim["c2"],
              "prompt_tokens": record.get("tokens_in"), "output_tokens": record.get("tokens_out"),
              "seconds": record.get("seconds")}
        for t in ("retrieval", "latest", "twohop", "aggregate", "copy"):
            ks = [k for k in KEYS if TYPE_OF[k] == t]
            ev[f"{t}_exact"], ev[f"{t}_items"] = sum(exact[k] for k in ks), len(ks)
        for k in KEYS:
            ev[f"exact_{k}"] = exact[k]
            ev[f"kept_{k}"] = int(w.kept[k])
        return ev

    def event_axes(self, events):
        return {self.axes[0]: round(events["answered_exactly"] / events["items"], 2)}


@register
class LongLedgerHard8k(_HardLedger):
    name, axes, target_tokens = "long-ledger-hard-8k", ("ledger-hard-8k",), 8_000


@register
class LongLedgerHard8kCut(_HardLedger):
    name, axes, target_tokens, cut = "long-ledger-hard-8k-cut", ("ledger-hard-8k-cut",), 8_000, True


@register
class LongLedgerHard50k(_HardLedger):
    name, axes, target_tokens = "long-ledger-hard-50k", ("ledger-hard-50k",), 50_000


@register
class LongLedgerHard50kCut(_HardLedger):
    name, axes, target_tokens, cut = "long-ledger-hard-50k-cut", ("ledger-hard-50k-cut",), 50_000, True


@register
class LongLedgerHard100k(_HardLedger):
    name, axes, target_tokens = "long-ledger-hard-100k", ("ledger-hard-100k",), 100_000


@register
class LongLedgerHard100kCut(_HardLedger):
    name, axes, target_tokens, cut = "long-ledger-hard-100k-cut", ("ledger-hard-100k-cut",), 100_000, True
