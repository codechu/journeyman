#!/usr/bin/env python3
"""The Long Ledger, hard variant — scoring, distractors and the cut control (offline)."""
import json
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from journeyman import scenes  # noqa: E402,F401
from journeyman.driver import run_grid  # noqa: E402
from journeyman.record import RunDir  # noqa: E402
from journeyman.scene import REGISTRY  # noqa: E402
from journeyman.scenes import long_ledger_hard as H  # noqa: E402

SEED = 4242


class _Agent:
    model = "scripted"

    def __init__(self, answers):
        self.answers, self.sent = answers, False

    def chat(self, messages, tools, seed=None):
        usage = {"prompt_tokens": 10, "completion_tokens": 5}
        if self.answers is not None and not self.sent:
            self.sent = True
            return ({"role": "assistant", "content": None, "tool_calls": [
                {"id": "c1", "type": "function", "function": {
                    "name": "report", "arguments": json.dumps(self.answers)}}]}, usage)
        return ({"role": "assistant", "content": "done"}, usage)


def _cell(scene, answers):
    with tempfile.TemporaryDirectory() as tmp:
        rd = RunDir(root=tmp, stamp="t")
        run_grid(_Agent(answers), [scene], [SEED], rd, log=lambda *_: None)
        return list(rd.read_cells())[0]


def _truth(cut=False):
    w = H._HWorld(SEED, 8_000, cut)
    w.build()
    return w, dict(w.ans)


class TestHard(unittest.TestCase):
    def test_perfect_answers_score_all_items(self):
        _, ans = _truth()
        c = _cell("long-ledger-hard-8k", ans)
        self.assertEqual(c["events"]["answered_exactly"], 17)
        self.assertEqual(c["event_axes"], {"ledger-hard-8k": 1.0})

    def test_each_type_fails_alone(self):
        _, ans = _truth()
        bad = {"retrieval": ("r3", "ZZ-0000-Z"), "latest": ("u1", "ZZ-0000-Z"),
               "twohop": ("h2", "W00-Z00"), "aggregate": ("a1", "99"),
               "copy": ("c1", ans["c1"].replace("gauge", "gauqe", 1))}
        for t, (k, v) in bad.items():
            ev = _cell("long-ledger-hard-8k", dict(ans, **{k: v}))["events"]
            self.assertEqual(ev["answered_exactly"], 16, t)
            self.assertEqual(ev[f"exact_{k}"], 0, t)
            self.assertEqual(ev[f"{t}_exact"], ev[f"{t}_items"] - 1, t)
        self.assertLess(_cell("long-ledger-hard-8k", dict(ans, c1=bad["copy"][1]))["events"]["copy_similarity_c1"], 1.0)

    def test_aggregates_tolerate_units_but_not_the_released_count(self):
        w, ans = _truth()
        ok = dict(ans, a3=f"{ans['a3']} t", a1=f"**{ans['a1']}**")
        self.assertEqual(_cell("long-ledger-hard-8k", ok)["events"]["aggregate_exact"], 3)
        text = w.text()
        placed = text.count("customs hold placed on consignment") 
        self.assertGreater(placed, int(ans["a1"]) + int(ans["a2"]))   # others' holds exist as look-alikes

    def test_latest_value_is_the_last_stamped_and_older_ones_exist(self):
        w, ans = _truth()
        ship = w.ask["u1"].split("vessel ")[1][:-1]
        lines = [l for l in w.text().split("\n") if ship in l]
        self.assertEqual(len(lines), 4)
        self.assertTrue(lines[-1].endswith(ans["u1"]))
        stamps = [l[:13] for l in lines]
        self.assertEqual(stamps, sorted(stamps))

    def test_near_identical_distractors_exist_for_retrieval(self):
        w, _ = _truth()
        ship = w.ask["r1"].split("vessel ")[1][:-1]
        adj = ship.split(" ")[1].split("-")[0]
        lines = [l for l in w.text().split("\n") if f" {adj}-" in l and "was assigned lock-code" in l]
        self.assertGreaterEqual(len(lines), 4)

    def test_cut_drops_first_half_and_marks_removed_items(self):
        full, ans = _truth(False)
        cut, _ = _truth(True)
        self.assertLess(len(cut.text()), 0.6 * len(full.text()))
        kept = [k for k in H.KEYS if cut.kept[k]]
        self.assertTrue(set(kept) <= {"r4", "r5", "r6", "u1", "u2", "u3", "h1", "h2", "h3", "a1", "a2", "a3", "c2"})
        self.assertIn("r6", kept)
        self.assertNotIn("r1", kept)
        self.assertNotIn(ans["r1"], cut.text())
        self.assertIn(ans["r6"], cut.text())

    def test_cut_scene_splits_score_into_kept_and_removed(self):
        _, ans = _truth(True)
        w, _ = _truth(True)
        only_kept = {k: (ans[k] if w.kept[k] else "?") for k in H.KEYS}
        ev = _cell("long-ledger-hard-8k-cut", only_kept)["events"]
        self.assertEqual(ev["exact_kept"], ev["items_kept"])
        self.assertEqual(ev["exact_removed"], 0)
        self.assertEqual(ev["items_kept"] + ev["items_removed"], 17)

    def test_registered_not_standard_deterministic(self):
        for n in ("long-ledger-hard-8k", "long-ledger-hard-100k-cut"):
            self.assertIn(n, REGISTRY)
        a = REGISTRY["long-ledger-hard-8k"]().build(1).task
        self.assertEqual(a, REGISTRY["long-ledger-hard-8k"]().build(1).task)
        self.assertNotEqual(a, REGISTRY["long-ledger-hard-8k"]().build(2).task)
        src = open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                                "journeyman", "__main__.py")).read()
        self.assertNotIn("long-ledger", src)


if __name__ == "__main__":
    unittest.main()
