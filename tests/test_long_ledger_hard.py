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

    def test_aggregate_accepts_only_a_whole_single_integer(self):
        w, ans = _truth()
        n = int(ans["a1"])
        for good in (str(n), f" {n} ", f"{n}.", f"**{n}**", f"`{n}`", f'"{n}"'):
            self.assertEqual(H._exact_int(good), n, good)
            self.assertEqual(_cell("long-ledger-hard-8k", dict(ans, a1=good))["events"]["exact_a1"], 1, good)
        self.assertEqual(H._exact_int("1,246"), 1246)
        self.assertEqual(H._exact_int("1246"), 1246)
        for bad in (f"{n}.9", f"{n} or {n + 1}", f"about {n}", f"about {n} holds", f"{n} holds",
                    f"{n} t", f"{n}.5", f"{n} or {n + 1} t", "1,24", "12,3456", f"-{n}", "", " ", "NOT-IN-LEDGER"):
            self.assertIsNone(H._exact_int(bad), bad)
            self.assertEqual(_cell("long-ledger-hard-8k", dict(ans, a1=bad))["events"]["exact_a1"], 0, bad)

    def test_aggregate_hedged_around_the_true_count_scores_zero_on_every_aggregate(self):
        _, ans = _truth()
        hedged = dict(ans, a1=f"{ans['a1']} or {int(ans['a1']) + 1}", a2=f"about {ans['a2']}",
                      a3=f"{ans['a3']} or {int(ans['a3']) + 1}")
        ev = _cell("long-ledger-hard-8k", hedged)["events"]
        self.assertEqual(ev["aggregate_exact"], 0)
        self.assertEqual(ev["answered_exactly"], 14)

    def test_released_holds_make_the_count_a_trap(self):
        w, ans = _truth()
        placed = w.text().count("customs hold placed on consignment")
        self.assertGreater(placed, int(ans["a1"]) + int(ans["a2"]))

    def test_non_string_answers_do_not_crash_and_score_zero(self):
        w, ans = _truth()
        bad = dict(ans, r1=["x"], r2={"a": 1}, u1=None, h1=1.5, a1=True, c1=[1, 2], c2=7)
        for scene in ("long-ledger-hard-8k", "long-ledger-hard-8k-cut"):
            ev = _cell(scene, bad)["events"]
            for k in ("r1", "r2", "u1", "h1", "a1", "c1", "c2"):
                self.assertEqual(ev[f"exact_{k}"], 0, (scene, k))
        self.assertEqual(_cell("long-ledger-hard-8k", dict(ans, a2=int(ans["a2"])))["events"]["exact_a2"], 1)
        exact, sim = H.score_answers(["not", "a", "dict"], w)
        self.assertEqual(sum(exact.values()), 0)
        for scene in ("long-ledger-hard-8k",):
            self.assertEqual(_cell(scene, ["not", "a", "dict"])["events"]["answered_exactly"], 0)

    def test_retrieval_with_extra_words_around_the_right_code_scores_zero(self):
        _, ans = _truth()
        for k in ("r1", "u1", "h1"):
            ev = _cell("long-ledger-hard-8k", dict(ans, **{k: f"{ans[k]} (assigned to the vessel)"}))["events"]
            self.assertEqual(ev[f"exact_{k}"], 0, k)

    def test_near_consignment_differs_in_exactly_one_digit_and_is_never_the_original(self):
        w = H._HWorld(SEED, 8_000, False)
        for c in ("CN-123456", "CN-000000", "CN-999999"):
            n = w._cons_near(c)
            self.assertNotEqual(n, c)
            self.assertEqual(len(n), len(c))
            self.assertEqual(sum(a != b for a, b in zip(n, c)), 1, c)
            self.assertEqual(n[:3], "CN-")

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

    def test_exact_removed_counts_removed_items_that_are_answered_correctly(self):
        w, ans = _truth(True)
        ev = _cell("long-ledger-hard-8k-cut", ans)["events"]
        self.assertGreater(ev["items_removed"], 0)
        self.assertEqual(ev["exact_removed"], ev["items_removed"])
        self.assertEqual(ev["exact_kept"], ev["items_kept"])
        half = {k: (ans[k] if k == "r1" else "?") for k in H.KEYS}
        self.assertFalse(w.kept["r1"])
        ev2 = _cell("long-ledger-hard-8k-cut", half)["events"]
        self.assertEqual((ev2["exact_removed"], ev2["exact_kept"]), (1, 0))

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
