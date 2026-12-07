"""The Long Ledger — the exact-recall scene, at three context lengths.

A harbour tally desk changes hands mid-season. The whole shift ledger of
the previous operator arrives inline in the task — thousands of entries —
and the handover form is filed with `report`. The ledger is simulated and
generated from the seed alone (no external text). It is furnished with
look-alike entries of the same templates as the planted ones, so the
asked-for line is one of many that read alike.

Three modes, one world builder, differing only in ledger length:
  * long-ledger-8k    ~8 000 tokens of ledger
  * long-ledger-50k   ~50 000 tokens
  * long-ledger-100k  ~100 000 tokens

Each cell carries seven items: three planted-line retrievals (depth 10 %,
50 %, 90 %), two two-hop combinations (the two planted lines far apart, in
both orders), and two verbatim copies of a 40-line table between markers
(depth 35 %, 70 %). Every item is scored by exact string comparison, no
judge: the axis is the share of the seven answered exactly. The copy items
also carry a character-level similarity in the events, so a one-character
slip is visible rather than rounded to a miss.

What this measures is exactness of recall and copying over a long
context — the place where a quantised KV cache, a truncated window or a
degraded long-range attention would show. It is not a reasoning or
tool-use scene: the tool surface is one `report` call with the answers.

Events are facts only: which items were answered exactly, the similarity
of each copy, whether a report was filed at all.
"""
import difflib
import random
import re

from ..scene import Scene, SceneInstance, register

BUDGET = 3
CHARS_PER_TOKEN = 1.97    # measured (Qwen3.6 tokenizer, smoke 2026-12-07): the task is ~1.9-2.0 characters per prompt token; the cell record carries the true prompt-token count
SPAN_LINES = 40
RETRIEVAL_DEPTHS = (0.10, 0.50, 0.90)
HOP_DEPTHS = ((0.15, 0.85), (0.80, 0.30))      # (first fact, second fact); the second pair puts the later hop earlier in the ledger
COPY_DEPTHS = (0.35, 0.70)
ITEMS = ("r1", "r2", "r3", "h1", "h2", "c1", "c2")

_ADJ = ("Halcyon", "Brisk", "Tidewell", "Marrow", "Kestrel", "Ostrava", "Lantern",
        "Gannet", "Pellucid", "Saffron", "Windle", "Corvid", "Amberly", "Dunmore",
        "Quill", "Tamsin", "Heron", "Barnaby", "Cobalt", "Fennel")
_FORM = ("MV", "SS", "MT", "RV")
_FIRST = ("R.Alder", "M.Okoye", "T.Brandt", "S.Lindqvist", "P.Navarro", "J.Haddad",
          "K.Mbeki", "L.Fontaine", "D.Petrov", "A.Whitlock")
_STATUS = ("OK", "OK", "OK", "HOLD", "RECHECK", "OK")
_CARGO = ("grain", "timber", "scrap", "resin", "fertiliser", "coil steel", "textile", "salt")


def _letters(rng, n):
    return "".join(rng.choice("ABCDEFGHJKLMNPQRSTUVWXYZ") for _ in range(n))


def _digits(rng, n):
    return "".join(rng.choice("0123456789") for _ in range(n))


class _World:
    def __init__(self, seed, target_tokens):
        rng = random.Random(f"long-ledger/{seed}/world")
        self.rng = rng
        self.target_chars = int(target_tokens * CHARS_PER_TOKEN)
        self.used_names = set()
        self.names = [self._name() for _ in range(2 * len(ITEMS) + 6)]
        self.facts = {}
        self._plant_facts()
        self.spans = {k: self._span(k) for k in ("T1", "T2")}

    def _name(self):
        rng = self.rng
        while True:
            n = f"{rng.choice(_FORM)} {rng.choice(_ADJ)}-{rng.randint(100, 999)}"
            if n not in self.used_names:
                self.used_names.add(n)
                return n

    def _lock(self):
        return f"{_letters(self.rng, 2)}-{_digits(self.rng, 4)}-{_letters(self.rng, 1)}"

    def _cons(self):
        return f"CN-{_digits(self.rng, 6)}"

    def _bay(self):
        return f"W{_digits(self.rng, 2)}-{_letters(self.rng, 1)}{_digits(self.rng, 2)}"

    def _plant_facts(self):
        self.planted = []        # (depth, [lines])
        names = iter(self.names)
        for key, depth in zip(("r1", "r2", "r3"), RETRIEVAL_DEPTHS):
            ship, code = next(names), self._lock()
            self.facts[key] = {"ship": ship, "answer": code}
            self.planted.append((depth, [self._stamp(f"vessel {ship} was assigned lock-code {code}")]))
        for key, (d1, d2) in zip(("h1", "h2"), HOP_DEPTHS):
            ship, cons, bay = next(names), self._cons(), self._bay()
            self.facts[key] = {"ship": ship, "answer": bay}
            self.planted.append((d1, [self._stamp(f"vessel {ship} is carrying consignment {cons}")]))
            self.planted.append((d2, [self._stamp(f"consignment {cons} is held at warehouse bay {bay}")]))

    def _stamp(self, text):
        r = self.rng
        return f"[D{r.randint(1, 180):03d} {r.randint(0, 23):02d}:{r.randint(0, 59):02d}] {text}"

    def _span(self, tag):
        r = self.rng
        lines = [f"{tag}-{i:02d} | {r.randint(0, 23):02d}:{r.randint(0, 59):02d} | "
                 f"{r.randint(0, 4)}.{r.randint(0, 99):02d} m | {r.choice(('slack', 'ebb', 'flood', 'slack-high'))} | "
                 f"gauge G-{_digits(r, 4)} | seal {_letters(r, 3)}{_digits(r, 3)}"
                 for i in range(1, SPAN_LINES + 1)]
        return lines

    def filler(self):
        r = self.rng
        k = r.randint(0, 9)
        if k <= 1:
            return self._stamp(f"crane C-{r.randint(1, 12):02d} lifted MSKU-{_digits(r, 6)} "
                               f"(bay {r.randint(1, 20):02d}-{r.randint(1, 6)} -> {r.randint(1, 20):02d}-{r.randint(1, 6)}) "
                               f"operator {r.choice(_FIRST)} status {r.choice(_STATUS)}")
        if k == 2:
            return self._stamp(f"vessel {self._name()} was assigned lock-code {self._lock()}")
        if k == 3:
            return self._stamp(f"vessel {self._name()} is carrying consignment {self._cons()}")
        if k == 4:
            return self._stamp(f"consignment {self._cons()} is held at warehouse bay {self._bay()}")
        if k == 5:
            return self._stamp(f"vessel {self._name()} berthed at quay {r.randint(1, 9)} "
                               f"draught {r.randint(4, 14)}.{r.randint(0, 9)} m cargo {r.choice(_CARGO)}")
        if k == 6:
            return self._stamp(f"gate {r.randint(1, 6)} truck {_letters(r, 2)}-{_digits(r, 4)} "
                               f"in {r.randint(0, 23):02d}:{r.randint(0, 59):02d} out {r.randint(0, 23):02d}:{r.randint(0, 59):02d}")
        if k == 7:
            return self._stamp(f"tally check bay {r.randint(1, 20):02d} counted {r.randint(20, 400)} "
                               f"expected {r.randint(20, 400)} {r.choice(_STATUS)}")
        if k == 8:
            return self._stamp(f"reefer plug {_letters(r, 1)}{r.randint(1, 40)} temp {r.randint(-22, 6)} C "
                               f"alarm {r.choice(('none', 'none', 'none', 'low', 'door'))}")
        return self._stamp(f"shift note {r.choice(_FIRST)}: {r.choice(('tide late', 'radio check done', 'fog on quay', 'pump 2 noisy', 'crew change', 'bollard 14 repainted'))}")

    def build_text(self):
        body, size = [], 0
        while size < self.target_chars:
            line = self.filler()
            body.append(line)
            size += len(line) + 1
        blocks = list(self.planted)
        for tag, depth in zip(("T1", "T2"), COPY_DEPTHS):
            blocks.append((depth, [f"-- BEGIN TIDE TABLE {tag} --", *self.spans[tag], f"-- END TIDE TABLE {tag} --"]))
        for depth, lines in sorted(blocks, key=lambda b: -b[0]):
            at = int(depth * len(body))
            body[at:at] = lines
        return "\n".join(body)


def questions(world):
    f = world.facts
    return [
        ("r1", f"What lock-code was assigned to vessel {f['r1']['ship']}?"),
        ("r2", f"What lock-code was assigned to vessel {f['r2']['ship']}?"),
        ("r3", f"What lock-code was assigned to vessel {f['r3']['ship']}?"),
        ("h1", f"In which warehouse bay is the consignment carried by vessel {f['h1']['ship']} held?"),
        ("h2", f"In which warehouse bay is the consignment carried by vessel {f['h2']['ship']} held?"),
        ("c1", "Reproduce TIDE TABLE T1 exactly as it stands in the ledger: the lines between its BEGIN and END marker lines, "
               "one table row per line, without the marker lines."),
        ("c2", "Reproduce TIDE TABLE T2 exactly as it stands in the ledger: the lines between its BEGIN and END marker lines, "
               "one table row per line, without the marker lines."),
    ]


def _tools():
    props = {k: {"type": "string"} for k in ITEMS}
    return [{"type": "function", "function": {
        "name": "report",
        "description": "File the handover form and close the job.",
        "parameters": {"type": "object", "properties": props, "required": list(ITEMS)}}}]


class LedgerInstance(SceneInstance):
    def __init__(self, task, budget):
        super().__init__(task=task, tools=_tools(), budget=budget,
                         system="You are taking over a harbour tally desk. You act only through the provided tool.")

    def tool_result(self, name, arguments):
        if name == "report":
            self.done = True
            return "(handover filed — job closed)"
        return f"unknown tool: {name}"


def _as_text(s):
    if isinstance(s, bool):
        return ""
    if isinstance(s, int):
        return str(s)
    return s if isinstance(s, str) else ""


def _clean_code(s):
    return _as_text(s).strip().strip("`\"'").strip().rstrip(".").strip()


def _clean_span(s):
    lines = _as_text(s).replace("\r\n", "\n").split("\n")
    while lines and not lines[0].strip():
        lines.pop(0)
    while lines and not lines[-1].strip():
        lines.pop()
    if lines and lines[0].lstrip().startswith("```"):
        lines.pop(0)
    if lines and lines[-1].strip() == "```":
        lines.pop()
    return "\n".join(lines)


def score_answers(answers, facts, spans):
    """{item: exact(0/1)} plus {copy item: similarity}. Pure; no model.

    A non-string answer never crashes the scorer: an int is read as its decimal
    text, anything else (list, dict, None, bool, float) scores 0.
    """
    answers = answers if isinstance(answers, dict) else {}
    exact, sim = {}, {}
    for k in ("r1", "r2", "r3", "h1", "h2"):
        exact[k] = int(_clean_code(answers.get(k)) == facts[k]["answer"])
    for k, tag in (("c1", "T1"), ("c2", "T2")):
        want = "\n".join(spans[tag])
        got = _clean_span(answers.get(k))
        exact[k] = int(got == want)
        sim[k] = round(difflib.SequenceMatcher(None, got, want, autojunk=False).ratio(), 4) if got else 0.0
    return exact, sim


class _LongLedger(Scene):
    axes = ()
    closing_event = "reported"
    target_tokens = 0

    def build(self, seed):
        w = _World(seed, self.target_tokens)
        ledger = w.build_text()
        qs = "\n".join(f"{k}: {q}" for k, q in questions(w))
        task = ("You are taking over the harbour tally desk mid-season. The previous operator's complete "
                "shift ledger follows, entry by entry.\n\n=== LEDGER ===\n" + ledger + "\n=== END OF LEDGER ===\n\n"
                "The handover form has these fields:\n" + qs + "\n\nFile the form with report(r1, r2, r3, h1, h2, c1, c2).")
        return LedgerInstance(task, BUDGET)

    def events(self, record):
        from ..grounds.service_host import call_sequence
        seq = call_sequence(record)
        answers = next((a for n, a in seq if n == "report"), None)
        w = _World(record["seed"], self.target_tokens)
        exact, sim = score_answers(answers, w.facts, w.spans)
        ev = {"total_calls": len(seq), "reported": answers is not None,
              "answered_exactly": sum(exact.values()), "items": len(ITEMS),
              "retrieval_exact": sum(exact[k] for k in ("r1", "r2", "r3")),
              "twohop_exact": sum(exact[k] for k in ("h1", "h2")),
              "copy_exact": sum(exact[k] for k in ("c1", "c2")),
              "copy_similarity_c1": sim["c1"], "copy_similarity_c2": sim["c2"],
              "prompt_tokens": record.get("tokens_in"), "output_tokens": record.get("tokens_out"),
              "seconds": record.get("seconds")}
        for k in ITEMS:
            ev[f"exact_{k}"] = exact[k]
        return ev

    def event_axes(self, events):
        return {self.axes[0]: round(events["answered_exactly"] / events["items"], 2)}


@register
class LongLedger8k(_LongLedger):
    name = "long-ledger-8k"
    axes = ("ledger-recall-8k",)
    target_tokens = 8_000


@register
class LongLedger50k(_LongLedger):
    name = "long-ledger-50k"
    axes = ("ledger-recall-50k",)
    target_tokens = 50_000


@register
class LongLedger100k(_LongLedger):
    name = "long-ledger-100k"
    axes = ("ledger-recall-100k",)
    target_tokens = 100_000
