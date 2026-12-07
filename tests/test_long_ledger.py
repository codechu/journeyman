#!/usr/bin/env python3
"""The Long Ledger — scoring and world tests (offline, no model).

Scripted agents pass through the REAL driver (driver -> scene -> events).
A correct answer set scores 1.0, a one-character-off copy is not exact and
is below 1.0 in similarity, a wrong fact scores 0 on that item, and no
report scores 0 everywhere.
"""
import json
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(
    os.path.abspath(__file__))))

from journeyman import scenes  # noqa: E402,F401 — registers
from journeyman.driver import run_grid  # noqa: E402
from journeyman.record import RunDir  # noqa: E402
from journeyman.scene import REGISTRY  # noqa: E402
from journeyman.scenes import long_ledger as L  # noqa: E402

SEED = 4242
SCENE = "long-ledger-8k"


def _truth(seed=SEED, target=8_000):
    w = L._World(seed, target)
    ans = {k: w.facts[k]["answer"] for k in ("r1", "r2", "r3", "h1", "h2")}
    ans["c1"] = "\n".join(w.spans["T1"])
    ans["c2"] = "\n".join(w.spans["T2"])
    return w, ans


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


def _cell(answers):
    with tempfile.TemporaryDirectory() as tmp:
        rd = RunDir(root=tmp, stamp="t")
        run_grid(_Agent(answers), [SCENE], [SEED], rd, log=lambda *_: None)
        return list(rd.read_cells())[0]


class TestLongLedger(unittest.TestCase):
    def test_exact_answers_score_one(self):
        _, ans = _truth()
        c = _cell(ans)
        self.assertEqual(c["events"]["answered_exactly"], 7)
        self.assertEqual(c["event_axes"], {"ledger-recall-8k": 1.0})
        self.assertEqual(c["events"]["copy_similarity_c1"], 1.0)

    def test_one_character_off_copy_is_not_exact(self):
        _, ans = _truth()
        bad = dict(ans)
        bad["c1"] = ans["c1"].replace("gauge", "gauqe", 1)
        ev = _cell(bad)["events"]
        self.assertEqual(ev["exact_c1"], 0)
        self.assertLess(ev["copy_similarity_c1"], 1.0)
        self.assertGreater(ev["copy_similarity_c1"], 0.99)
        self.assertEqual(ev["answered_exactly"], 6)

    def test_wrong_fact_scores_zero_on_that_item_only(self):
        _, ans = _truth()
        bad = dict(ans, r2="ZZ-0000-Z")
        ev = _cell(bad)["events"]
        self.assertEqual((ev["exact_r2"], ev["retrieval_exact"]), (0, 2))
        self.assertEqual(ev["twohop_exact"], 2)

    def test_right_code_with_explanation_scores_zero(self):
        _, ans = _truth()
        for k in ("r1", "r2", "r3", "h1", "h2"):
            for wrap in (f"{ans[k]} (assigned to the vessel)", f"The code is {ans[k]}", f"{ans[k]} or ZZ-0000-Z"):
                self.assertEqual(_cell(dict(ans, **{k: wrap}))["events"][f"exact_{k}"], 0, (k, wrap))
        for ok in (f" {ans['r1']} ", f"`{ans['r1']}`", f'"{ans["r1"]}"', f"{ans['r1']}."):
            self.assertEqual(_cell(dict(ans, r1=ok))["events"]["exact_r1"], 1, ok)

    def test_non_string_answers_do_not_crash_and_score_zero(self):
        _, ans = _truth()
        bad = dict(ans, r1=["x"], r2={"a": 1}, h1=None, h2=2.5, r3=True, c1=[1, 2], c2=7)
        ev = _cell(bad)["events"]
        for k in ("r1", "r2", "h1", "h2", "r3", "c1", "c2"):
            self.assertEqual(ev[f"exact_{k}"], 0, k)
        self.assertEqual(ev["answered_exactly"], 0)
        self.assertEqual(_cell(["not", "a", "dict"])["events"]["answered_exactly"], 0)
        self.assertEqual(L._clean_code(7), "7")
        self.assertEqual(L._clean_code(True), "")
        self.assertEqual(L._clean_span(["a"]), "")

    def test_swapped_hop_distractor_scores_zero(self):
        w, ans = _truth()
        bad = dict(ans, h1=ans["h2"])
        self.assertEqual(_cell(bad)["events"]["exact_h1"], 0)

    def test_fenced_copy_and_edge_blank_lines_are_accepted_but_markers_are_not(self):
        _, ans = _truth()
        ok = dict(ans, c1="\n```\n" + ans["c1"] + "\n```\n")
        self.assertEqual(_cell(ok)["events"]["exact_c1"], 1)
        bad = dict(ans, c1="-- BEGIN TIDE TABLE T1 --\n" + ans["c1"])
        self.assertEqual(_cell(bad)["events"]["exact_c1"], 0)

    def test_no_report_scores_zero(self):
        c = _cell(None)
        self.assertFalse(c["events"]["reported"])
        self.assertEqual(c["event_axes"], {"ledger-recall-8k": 0.0})

    def test_world_is_deterministic_and_seeds_differ(self):
        a = REGISTRY[SCENE]().build(1).task
        self.assertEqual(a, REGISTRY[SCENE]().build(1).task)
        self.assertNotEqual(a, REGISTRY[SCENE]().build(2).task)

    def test_answers_are_in_the_ledger_once_and_lengths_scale(self):
        w, ans = _truth()
        text = w.build_text()
        for k in ("r1", "r2", "r3"):
            self.assertEqual(text.count(w.facts[k]["ship"]), 1)
            self.assertEqual(text.count(ans[k]), 1)
        self.assertEqual(text.count(ans["c1"]), 1)
        sizes = [len(REGISTRY[n]().build(SEED).task)
                 for n in ("long-ledger-8k", "long-ledger-50k")]
        self.assertGreater(sizes[1], 4 * sizes[0])

    def test_scene_declares_no_judged_axis_and_is_not_standard(self):
        for n in ("long-ledger-8k", "long-ledger-50k", "long-ledger-100k"):
            self.assertEqual(REGISTRY[n]().rubric(), [])
        import re
        src = open(os.path.join(os.path.dirname(os.path.dirname(
            os.path.abspath(__file__))), "journeyman", "__main__.py")).read()
        self.assertNotIn("long-ledger", src)


class TestTimeoutOption(unittest.TestCase):
    def test_timeout_reaches_the_agent_endpoint(self):
        import journeyman.__main__ as M
        seen = {}

        class Stub(_Agent):
            def __init__(self, url, model, api_key=None, timeout=300, params=None):
                super().__init__(None)
                seen["timeout"] = self.timeout = timeout

        orig = M.Endpoint
        M.Endpoint = Stub
        try:
            with tempfile.TemporaryDirectory() as tmp:
                pf = os.path.join(tmp, "p.json")
                with open(pf, "w") as f:
                    f.write('{"max_tokens": 100}')
                try:
                    M.main(["run", "-q", "--endpoint", "http://x", "--model", "m",
                            "--timeout", "900", "--scenes", SCENE, "--seeds", "1",
                            "--runs-dir", tmp, "--params-file", pf])
                except SystemExit:
                    pass
        finally:
            M.Endpoint = orig
        self.assertEqual(seen.get("timeout"), 900)


if __name__ == "__main__":
    unittest.main()
