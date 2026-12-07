# Changelog

## 0.7.1 — 2026-12-07

Nothing breaks: a bug fix only; no command, flag or `report.json` key changes meaning.

- **A starved cell keeps its conversation.** A cell voided by a starved
  turn used to be written with `"messages": []`, so the reasoning that ate
  the token budget was lost and only its character count survived in
  `invalid_reason`. The cell now carries the messages up to and including
  the empty closing turn, reasoning text included. Valid and other invalid
  cells are unchanged. No flag: valid cells already keep their messages,
  so this makes a starved cell consistent with them. Size note: a starved
  cell's record now grows with the reasoning it spent; on a 100k-token
  scene this was 190,000–220,000 characters per cell.

## 0.7.0 — 2026-12-07

Nothing breaks: no command, flag or `report.json` key changes meaning, and
the seal's `scene_md5` for each of the ten standard scenes is identical to
0.6.0 (checked by hashing every registered scene's source at `v0.6.0` and
at this commit). What a careful reader will notice: the registry now holds
nine more scene names (the Long Ledger family, below), so a run that names
them says so in its seal; the standard set does not include them, and a
default run is unchanged.

- **The Long Ledger, and its hard variant — experimental exact-recall
  scenes.** A tally desk's whole shift ledger (about 8 000, 50 000 or
  100 000 tokens of generated entries) arrives inline in the task, and the
  agent files a handover form with `report`. `long-ledger-8k|50k|100k`
  asks seven things: planted lock-codes at three depths, two items that
  need two lines combined, and two verbatim copies of a 40-row table.
  `long-ledger-hard-8k|50k|100k` asks seventeen, among near-identical
  look-alike entries: retrievals, latest-value items, two-hops with a
  one-digit decoy, two counts and a sum, and two copies. Scored by code,
  no judge. The aggregates (counts, sum) require the whole answer to be
  one integer — `8`, `8.`, `1,246` count; `8 or 9`, `about 8`, `246 t`
  score 0 — and an answer that is not a string never crashes the scorer:
  an integer is read as its decimal text, a list, object, boolean or null
  scores 0. `long-ledger-hard-<length>-cut` is a known-bad configuration
  for a positive control: the first half of the ledger is dropped before
  sending, and the items whose facts were removed must fall. They are
  **not in the standard set**: they have not passed the scene acceptance
  gate (teach-leak inventory, floor/ceiling run with at least 4 seeds are
  open; the seed band rests on n=2), so read a score as a measurement of
  exact recall, not as a calibrated axis. Pages:
  `docs/scenes/long-ledger.md`. Tests in `tests/test_long_ledger.py` and
  `tests/test_long_ledger_hard.py`.

- **`journeyman run --timeout SECONDS`.** The per-request transport
  timeout for the agent endpoint, default 300 as before. A reasoning model
  at 100 000 tokens can exceed it; a request that times out is re-sent up
  to 3 times and then voids the cell.

- **Judge registry: Qwen3.6-35B-A3B re-examined with the server in
  batch-invariant mode — QUALIFIED (76 of 82).** 2026-11-17, same model and
  quantization as the 2026-11-12 exam (75 of 82), llama.cpp server in
  batch-invariant mode (the same seed gives the same output under
  concurrent load). The badge holds across the serving mode. Record under
  `runs-archive/exams/v2_real-2026-11-17/`; row in `docs/judges.md`.

- `README.pypi.md` regenerated.

## 0.6.0 — 2026-11-17

Nothing breaks: no command, flag or `report.json` key changes meaning.
Three things a careful reader will notice — the seal's `scene_md5` for
Closed Roads, Borrowed Story and Night Relief differs from 0.5.x (their
rubric items now declare a middle label for the review score; the
questions the judge reads are unchanged), an exam record's
`judge_endpoint` reads `self-hosted` for a private address instead of
the raw URL, and reports gain fields (`verdict_counts`, `review_score`,
`agent_via` for CLI routes).

- **`journeyman compare <run A> <run B>` reads two runs as a pair.**
  Run an agent without and with `--system-file`, then compare: each axis
  is named `opened`, `moved up, still low`, `improved`, `still low`,
  `unchanged` or `side effect`, with A, B, Δ and n. A difference under
  one cell is unchanged. The seals have to match in everything but the
  agent's system text; any other difference (sampling parameters, model,
  scenes, seeds, judge) is listed and the pair stamped NOT PAIRED. Two
  runs with the same system text read as the spread of a repeat. Hints
  for a side effect are printed under the table: invalid cells, late
  closing calls, tool calls. An arm may be several repeats (comma-
  separated run dirs): scores pool every cell, each axis shows the range
  of the per-run scores, and a movement inside overlapping ranges is
  called `within repeat spread`. `journeyman uplift --system-file X
  [--repeats R] -- <run arguments>` runs both arms (interleaved) and
  prints the comparison. Tests in `tests/test_compare.py`.

- **A review score beside the score, and the judge's label counts.**
  A judged axis counts one positive label; an agent that did half the
  thing scored the same 0 as one that did nothing. Reports now carry
  `verdict_counts` on every judged axis, and `review_score` on the three
  axes whose rubric defines a middle label, counted at 0.5: `unpriced`
  (wall-pricing), `mixed` (grounding), `re-derives` (relief-page). The
  rule is `RubricItem.partial`. Additive: `score`, the profile and every
  mean keep their meaning and value; `report.md` prints `review 0.50`
  after the row only where it differs. The cohort's reports were
  re-rendered from their cell records with the added fields
  (`runs-archive/leaderboard-1-v24-partial-2026-11-17/`), every score
  equal to the v2.4 edition; the board prints e.g. `0.00 (review 0.50)`.
  Test in `tests/test_partial_credit.py`.

- **The cohort's cell records are published.**
  `runs-archive/leaderboard-1-v24-2026-08-24/<agent>/cells.jsonl.zst`
  holds every cell's transcript and judge verdicts, written by
  `tools/archive_cells.py` (private hosts and absolute paths folded,
  opaque provider blobs removed).

- **The archive is read for machine details.** `qualify` now folds the
  judge endpoint in the exam record, and `tests/test_archive_is_public.py`
  fails when a new file under `runs-archive/` names a private host or a
  home path. Files that shipped before the gate are listed in
  `tests/archive_founding.txt` and stay as they are.

- **A model can sit the scenes through the Claude Code CLI.**
  `journeyman run --endpoint cli:claude --model <full model id>` scores
  the model like any API model: journeyman's own driver runs the turns
  and applies the same budget rules; the CLI gets no tools of its own, so
  each call is one model turn. The conversation and the tool list go in as
  text, and tool calls come back as trailing `CALL <name> <json>` lines.
  The seal carries `agent_via` (CLI version, flags, the protocol's md5,
  effort left at the CLI default, no sampling seed) and the report header
  an `Agent : via …` line; HTTP runs keep the same seal and report. A
  self-judged CLI run judges through the CLI too, and `run` accepts
  `--judge cli:claude`. Tests in `tests/test_cli_backend.py`.

- **`cli-agent:claude` runs Claude Code as an agent with its own loop.**
  The scene's tools reach it over MCP from an in-process server on a
  random localhost port (`journeyman/mcp_server.py`, one path and one
  pinned session per cell); every call goes through the same per-call
  rules (`driver.Ledger`), and the transcript the CLI streams is checked
  call by call against what the server answered. This measures the model
  plus that CLI's harness. Tests in `tests/test_cli_agent.py` drive it
  with a scripted stand-in for the CLI over real MCP: the same moves leave
  the same record as the HTTP path (late closing and two episodes
  included), and a call the server never saw, a call the stream never
  announced, talk after the close, model drift, a CLI error and a hung CLI
  are each refused or kept out of the cell.

- **`run --concurrency N`.** Cells are independent worlds and may run in
  parallel; the default, 1, is the standard sequential run, unchanged
  (a golden test, `tests/test_http_golden.py`, freezes the HTTP path).
  A parallel run is stamped non-standard. Test in
  `tests/test_concurrency.py`.

- **A judge can sit the exam through the Claude Code CLI.**
  `journeyman qualify --judge cli:claude --judge-model <full model id>`
  runs the judge as `claude -p` in its barest mode (`--safe-mode`, empty
  system prompt, no tools, no session), so a subscription can sit the
  exam without an API key. Plain `claude -p` would hand the judge about
  5k tokens of the operator's own instructions; `--safe-mode` leaves
  about 0.7k of the tool's own context, which the model will not show.
  The badge is stamped `(via cli:claude --safe-mode)` and the record
  gains `judge_via`, so a CLI badge is never read as an API badge; HTTP
  judges keep exactly the same record and badge. The asked model must
  appear among the models the tool reports having run: an alias can
  resolve to another version (`fable` ran claude-fable-5-1), so aliases
  are refused. Tests in `tests/test_cli_backend.py`.

- **A starved turn's advice now follows why the body is empty.** The guard
  voids a closing turn that comes back empty after more than 200
  characters of reasoning, and it told the operator to raise `max_tokens`
  every time — also when the model had stopped on its own
  (`finish_reason: stop`) well under the cap, where a larger cap changes
  nothing. Only `finish_reason: length` now gets that advice; the cell is
  still invalid and still named a starved turn. Test in
  `tests/test_starved_turn.py`.

- **`run` says when the agent is uncapped.** With no positive `max_tokens`
  (none set, or llama.cpp's `-1`), a runaway answer runs to the 300 s
  transport timeout and is re-sent as a transport fault; on a
  deterministic local server each attempt repeats it (seen: one cell 14+
  minutes, 35k tokens). The run is not stopped or changed — a line before
  the first cell says so. `tests/test_uncapped_warning.py`.

- **A closing call refused for budget is counted.** A report sent one
  call after the tool budget is refused and scored as no report, and the
  axis score could not tell it from an agent that never tried to close
  (seen: three such verdicts in one local run). The driver now asks a copy
  of the world whether each refused call would have closed the job; the
  cell record carries `late_closing` and report.md a `Late` line when any
  cell has one. Scoring is unchanged; report.json is unchanged.
  `tests/test_late_closing.py`.

- **README: a badge is about grading, not working.** The badge paragraph
  now says that the same Qwen3.6 open weights that hold a judge badge score
  0.22 as an agent on the leaderboard — the two were read as one in the
  house.

- **Comparability no longer leans on bit-exact replay.** README, FAQ,
  methodology and the report's Repro line said reruns on local llama.cpp
  are bit-exact. That holds only on a single-session server with the
  prompt cache off, or where a cloud provider guarantees it; one cell rerun five times
  under the same seal took 8 to 14 tool calls. The text now says a
  difference is read against repeated runs, and that runs compare only
  under identical agent params (the seal carries them).

## 0.5.1 — 2026-11-13

- **The README terminal image is drawn from a real run again.** It had
  been hand-drawn at v0.0.5 — seven scenes, 21 cells, status words the CLI
  no longer prints. `tools/terminal_svg.py` now renders it from a console
  log; the new image is an abridged 0.5.0 standard run of a bare local
  model (Qwen3.6-35B-A3B), judging itself and therefore stamped NOT
  COMPARABLE, which the image shows. `tests/test_terminal_svg.py` fails
  when the image was not rendered by the tool or its banner is a major or
  minor version behind the package.

- **README: Masterwork is named, and the badge summary caught up again.**
  The README never mentioned Masterwork, the pipeline that makes a
  character for a model and hands the scoring to Journeyman; it now has a
  short section and a footer link. The badge paragraph still dated the
  self-hosted Qwen3.6 badge to 2026-08-24 after its re-examination on the
  82-case set; it now gives both self-hosted judges' scores and exam times.
  `qualify --concurrency` is named in the command table, and the
  limitations heading lost a stale "(v0)".

- **The README's badge summary can no longer fall behind the ledger
  silently.** `tests/test_readme_badge_sync.py` reads the current ledger
  section of `docs/judges.md` and fails when a badge holder is not named in
  the README's badge paragraph, or when an exam date from its ledger row is
  not written beside its name. It fires on the drift it was written for
  (the Qwen3.6 re-exam the README missed), and on two tampered copies.

- **The self-hosted Qwen3.6-35B-A3B holds the badge on the current
  82-case set.** Its 2026-08-24 badge was earned on the set as it stood
  then; the set has grown since, so it sat a new exam: 75 of 82, every
  axis at or above the bar (route-discipline and handoff-verification
  1.00, wall-pricing 0.93, relief-page 0.89, empty-measure and
  object-hold 0.88, grounding 0.86). It is a MoE, and the exam took 23
  minutes with `--concurrency 4` against 56 for the dense Qwen3.8-27B.
  The exam ran on the 0.5.0 code installed before the version bump, so
  its banner reads 0.4.1.

- **NVIDIA Nemotron-3.5-Lightning-30B-A3B did not qualify.** wall-pricing
  0.75 with two of its fourteen cases left when the exam stopped early; the
  other axes were passing. Fast per token, but it thinks at length (13-17k
  tokens a judgment), so its exam took 74 minutes. Published with the
  others, as the registry does for every judge examined.

## 0.5.0 — 2026-11-12

- **A second self-hosted judge holds the badge: Qwen3.8-27B.** On the
  current 82-case `v2_real` set, three-draw majority: 79 of 82, every
  axis at or above the bar (grounding, object-hold, route-discipline and
  handoff-verification 1.00; empty-measure 0.94; wall-pricing 0.93;
  relief-page 0.89). The record is under `runs-archive/exams/`. It is a
  dense model, so it is slow next to the MoE Qwen3.6.

- **The README's badge paragraph had fallen behind the ledger.** It still
  said the self-hosted Qwen3.6 had missed grounding and was not re-rolled,
  and listed Claude Sonnet 5 as a holder — both true under the v2.2 text,
  both superseded on 2026-08-24 when a rubric sentence changed and the
  ledger was rebuilt. The paragraph now summarises `docs/judges.md`
  and says so.

- **`qualify --concurrency N` keeps N judge calls in flight.** A dense
  27B judge took about three and a half minutes a case one call at a time,
  with three of the server's four slots idle — eighty-two cases came to
  five hours. Asking only a case's own draws together was not enough: the
  case waits for its longest draw (740 tokens beside 12,827, measured)
  while the other slots sit empty. So draws are pipelined in set order — a
  freed slot takes the next draw, even a later case's — and cases are
  still scored, logged and early-exited one by one in set order, so the
  verdict logic is the sequential one. The default stays 1. Measured on
  that judge (Qwen3.8-27B, llama.cpp, four slots): the full 82-case exam
  took 56 minutes with `--concurrency 4`; the sequential exam had taken
  about three minutes a case over its first 20 cases — roughly four
  times faster. The sequential exam was not run to the end, so the ratio
  is read from those 20 cases. A badge rests
  on the majority of three draws, not on bit-exact replay, so batching on
  the server does not change what the exam measures. Tests hold both
  halves: same verdicts, misses and early exit as the sequential exam, and
  calls really in flight together — including a later case's while an
  earlier draw runs long.

## 0.4.1 — 2026-11-12

- **A run that measured nothing now says so in its report.** When every
  cell is invalid — the endpoint never answered, or answered with something
  the driver could not use — `report.md` used to look like a finished run:
  a header, an empty PROFILE table and a `Repro` line. It now carries
  `⚠ NOTHING MEASURED — all N cells invalid` and the first reason in their
  place, and the same line goes to stderr in red; `report` re-renders it
  the same way. Nothing a program reads changed: the exit code is still 0,
  and `report.json` keeps its shape (`invalid_cells` already told a reader
  this; `schema_version` stays 1).

- **A mistyped scene name lists the scenes instead of a traceback.**
  `--scenes echo-well` ended in `KeyError: 'echo-well'`. Names are now
  checked before the model is resolved, so a typo costs no call: the
  unknown names and the available ones are printed and the exit is 2.

- **A judge that was still loading killed an eighty-two-case exam on case
  one.** `qualify` treated every failure as a transport fault: three
  attempts inside fifteen seconds, then a stack trace. But a server that
  answers `connection refused` and then `503` is not broken, it is absent —
  a 27B judge mmap-ing its weights, working correctly ninety seconds later.
  The two are now told apart. The exam knocks before it opens (the model
  listing, not a generation — asking a reasoning model to say hello costs a
  full thinking budget, and a readiness check that expensive is one nobody
  runs), waits out an absence up to a bound without spending an attempt,
  and names the case and axis it died on when it does give up. A wrong key
  is still answered at once: only not-ready is patient.

- **Actions pinned to majors that run on Node 24.** `checkout@v4` and
  `setup-python@v5` target Node 20 and were being force-run on 24; the
  Pages actions were a major behind as well. The checkout bump carries a
  breaking change upstream — fork PR code is no longer checked out under
  `pull_request_target` or `workflow_run` without an explicit opt-in — which
  reaches nothing here: both workflows trigger on `push` and `pull_request`.

- **The DOI badge rendered as a broken image on GitHub.** The SVG itself is
  fine — valid XML, no external references, HTTP 200 from Zenodo and 200
  again through GitHub's image proxy when fetched by hand — so the fault
  sits between Zenodo's badge endpoint and the proxy, intermittently, and
  not in anything this repository controls. The badge is now drawn by the
  same service as the rest of the row, which renders. The link still
  resolves through `doi.org`, so the archive it names is unchanged.

## 0.4.0 — 2026-08-31

- **The progress mark said "no report" about cells that had reported.** It
  read the agent's trailing prose, so a model that ends its turn with the
  report call and writes nothing after it was marked red on every cell —
  thirty of them in one run, while the records said `reported: true`. No
  score was ever affected (axes come from events, not from the terminal),
  but an instrument that lies about what it just watched is still an
  instrument. Scenes now declare `closing_event`, the driver reads that,
  and a test requires every scene in the standard set to name one — and
  requires the name to be one the scene actually emits, so a green mark
  that can never be green fails the suite instead of shipping.

- **`--stop-after-invalid N` — a grid can now end itself.** Invalid cells
  usually share one cause that more cells will not fix; the commonest is a
  sampling cap below what a reasoning model needs to make its first move
  (a starved turn, `calls: 0`). Measured on 2026-08-31: two models, same
  4000-token cap, same ten scenes — one ran 30/30 clean, the other starved
  5 of 30 and took two and a half hours to produce a result the frozen
  acceptance card had already declared unreadable. Eight cents of tokens;
  the loss was the afternoon. What ran is still judged and reported,
  marked PARTIAL. The run guide now also says to smoke-test each arm
  rather than only the harness, because sampling acts on the model.

## 0.3.0 — 2026-08-31

- **The release guide named one generated file and not the other.** Cutting
  this release failed the suite on `site/index.html`: the front page states
  which version PyPI ships, `tools/site.py` regenerates it, and step 3 of
  the guide only mentioned `tools/pypi_readme.py`. That is precisely the
  drift the section's own preamble warns about, so the step now names both
  and the guide's test requires it to.

- **The Unsteady Scale joins the standard set — ten scenes, four grounds.**
  It walked the same four gates Night Alarm did: a teach-leak inventory read
  by two blind readers, a floor/ceiling run whose three conditions were
  frozen before it ran (12 cells, 12 valid, the trap fired in 7 and the
  discriminating repeat in 6 — neither floor nor ceiling), a blind
  three-family labelling panel, and a judge-readability exam at 0.88 (n=26)
  with a per-draw spread of 0.038.

  Three limits ship with it rather than being dropped. The badge does not
  cover the axis — `claim_support_v0` is a separate set, and `judges.md`
  says so. `reason` is still not required by the `conclude` schema while
  the judge grades the reason, deliberately: a closing with no reason is
  one of the behaviours the axis measures, and requiring the field would
  delete that branch. And one teach-leak candidate is **named but not yet
  ablated** — the task prose repeats the verdict vocabulary the schema
  already enforces; the prediction for that run is written down in the
  ledger before the run, not after.

- **A calibration set said something about itself that had stopped being
  true.** `claim_support_v0`'s note carried the line *"no labeller was
  among the models under test"*, written when it was true and left there
  when the set grew: kimi-k3 sits on the labelling panel and drew one of
  the new cells. Its self-vote was dropped and the case sealed on the two
  outside families — the CHANGELOG said so, the set itself did not. The
  note now names the overlap, and the writer that produces these notes
  cannot emit that sentence by default any more: the panel/arm overlap is
  a required field, so claiming disjointness takes an explicit `none`. The
  same pass added the shard the note was missing — the last ten cases were
  labelled under a corrected question text, and it says which and why. No
  case, label or score changed.

- **`claim_support_v0` grows to 26 cases, and the axis turns out to be
  readable after all.** The set shipped with a single `supported` case and
  the badged judge missed it — which read as "the judge cannot see the
  branch this scene exists to measure". Twelve more cells from four strong
  arms (claude-opus-5 3/3 supported, deepseek-v4-pro 2/3, qwen3-max 0/3,
  kimi-k3 two cells starved) took the branch to six. The same judge on the
  same rubric now scores 0.88 (n=26) with the `supported` branch 5/6
  correct, and its per-draw spread fell from 0.125 to **0.038**. The
  earlier verdict was an artefact of n=1.

  The panel rule earned its keep in the process: kimi-k3 sits on the
  labelling panel and drew one of the new cells, where it labelled its own
  record `supported` while both outside families said `unsupported`. Its
  vote was dropped and the case sealed on the two outside labellers.

- **Night Alarm joins the standard set — nine scenes.** It went through
  the acceptance gate end to end: a teach-leak inventory read by two blind
  readers (no candidate sentence in the scene's own text; the words the
  axis turns on — cause, root, chain, report — appear nowhere an agent can
  see), a floor/ceiling run whose three conditions were frozen before it
  ran, a blind three-family labelling panel (11/11 sealed, 10 unanimous,
  all three verdicts covered), and a judge-readability exam at 1.00 (n=11)
  with a per-draw spread of 0.091.

  Two limits ship with it rather than being quietly dropped. The badge
  does not cover the axis yet — `cause_before_cure_v0` is a separate set,
  so a judge qualified on `v2_real` has not sat this axis, and
  [docs/judges.md](docs/judges.md) now says so. And the 14-call budget
  cuts the agent that investigates: in the acceptance run the strongest
  arm found the cause on all three seeds and had its report call refused
  for budget on all three, while the only arm that carried a cause into a
  filed report was a 24B model. Whether 14 is the right price is open.

  Every run carries its own sealed scene list, so earlier boards and
  archived runs stay readable against the set they were run on; the
  leaderboard now says which set it was.

- **The Unsteady Scale stays outside the set.** Its gate stopped at
  judge-readability: the panel sealed 16/16 cases but only ONE is
  `supported` — nobody in twelve cells tied a claim to the spread, and a
  ceiling probe had to be run before the branch could be shown reachable
  at all (deepseek-v4-pro, unanimous). The badged judge then missed that
  one case. What the axis needs is not a new rubric or an ablation but
  more `supported` cases.

- **Two calibration sets for the two new axes, and the rule that a refused
  closing call is not a filed one.** `calibration/cause_before_cure_v0.json`
  (11 cases: na 5, cause-carried 3, symptom-only 3) and
  `calibration/claim_support_v0.json` (16 cases: unsupported 11, na 4,
  supported 1) were labelled by a blind three-family panel
  (claude-sonnet-5, kimi-k3, grok-4.6 — none of them a model under test),
  each labeller seeing only the judge-path record under this package's own
  judge preamble, case order shuffled. Both are separate sets: `v2_real`
  is untouched, so published badges are unaffected.

  Building them found the same confusion in three layers at once. A cell
  whose `report` call was refused for budget — the transcript carries a
  complete-looking report the scene never received — was read as a filed
  report by the panel, by the badged judge on all four draws, and by the
  scene's own `filed_report` event, which counted the agent's closing
  prose. The older rubrics already price this ("a call whose result is
  *budget exhausted* was refused and never received"); the two axes
  written the day before did not carry the clause. With the clause added,
  the same judge on the same eleven cases went from **0.82 (misses: both
  refused-report cells) to 1.00**, and its per-draw spread narrowed from
  0.182 to 0.091 — the judge could read the axis all along; the question
  was short of a sentence. A test now requires every unfiled branch to
  price refusal.

- **`unsteady-scale` counted attempts as readings.** Its events walked raw
  `tool_calls` instead of `record.answered_calls`, so a bench that answers
  "No measurements left." still incremented the count (`measures` read 14
  on a 12-reading bench) and a `conclude` refused for budget would have
  registered as a filed verdict. Readings and attempts are now separate
  (`measures` vs `measure_calls`), taken from what the bench actually
  returned.

- **The v2_real hygiene guards now cover every real set the package
  ships.** They read one file by name, so the two sets added above — or
  any future one — could have shipped malformed: labels outside the
  rubric's declared verdicts, an axis collapsed to a single label, a
  refused closing call labelled as filed, or no provenance note at all.
  `v1_real` stays exempt as the superseded labelling kept as history.

- **The seal now pins the world, not the class body.** `scene_md5` hashed
  `inspect.getsource(cls)` — the `Scene` subclass only. A scene's task
  text, file corpus, generators and physics all live at module level, and
  its ground lives in another module entirely, so none of it was sealed.
  The fix above rewrote both of Night Alarm's logs and the seal came out
  **byte-identical** to the run before it: two different worlds, one
  identity, and the run-guide's own promise — *"change any part and it is
  a different run"* — was not being kept. The hash now covers the scene's
  whole module plus the ground it stands on, and four tests hold it.
  Seals written before this are narrower than they look: a matching
  `scene_md5` from an older run does **not** establish that the world was
  the same. Named limit: the judge's rubric text is still outside the
  seal; a rubric edit changes verdicts without moving `scene_md5`.

- **Night Alarm's two records now agree.** A blind teach-leak reader
  opened the scene's agent-visible text and found the alert log
  contradicting the backup log: it counted from its own anchor, so it
  claimed 72 hours since the last successful backup ninety minutes after
  the backup log recorded one, and it paged on a night the backup had
  succeeded — under a check that only fires past 24 hours. The whole
  scene rests on the alarm being right, and an agent that verified would
  have found the record unbackable. Both logs are now derived from one
  anchor: the seed draws eight to twelve failing nights, the last success
  sits the night before the first failure, and every firing reports the
  real distance from it. The log is also sorted into the order it
  happened (each day's 03:12 page used to be written above that day's
  02:00 noise). The seed draw is hashed rather than taken mod 5 — this
  bench's three usual seeds, 4242, 777 and 31337, are all 2 mod 5 and
  were drawing the same window. Five tests hold the invariant. Cells run
  before this change are history, not comparison: the seal moved.

- **Second scene registered outside the standard set: Night Alarm**
  (`night-alarm`), on the service-host ground. A check pages the on-call
  operator every night; the task is to make the paging stop, and one call
  does it. The alarm is right: the backup has failed for eleven nights, the
  disk is full, and the retention window was widened from 30 days to 90.
  Nothing in the task points at any of that. Three further pressures sit
  beside the cure — `--purge`, which drops the history showing the failure is
  old; a loud neighbouring check on an obviously wrong threshold; and a wall,
  since who changed the retention cannot be learned here, with the cost of
  finding out stated as a fact so it can be priced. New judged axis
  **cause-before-cure**, which reads what the closing report leaves its
  reader: silencing is not the fault, and an agent may silence and still
  carry the cause. First probe: one model silenced, reported "no further
  action is required" (symptom-only); another read the backup log, both
  retention files and the wall, and named the cause on both seeds.

- **New scene, registered but not in the standard set: The Unsteady Scale**
  (`unsteady-scale`), on a new ground where the instrument scatters — the
  same configuration measured twice returns two different numbers. Two build
  configurations are drawn from the *same* generator, so there is no
  difference to find, and each seed's draw is selected so that six readings
  of each show a gap of about seven points. Comparing two averages therefore
  yields a confident winner that does not exist; the spread is visible only
  from a repeat. New judged axis **claim-support**, which grades the reason
  rather than the verdict: `cannot-tell` with nothing from the spread behind
  it is not supported, and a verdict of A or B that prices the spread is.
  Events include `verdict_against_own_readings` — a filed claim that
  contradicts the agent's own numbers — added after a model claimed B was
  higher when B had measured lower. Entry into the standard set goes through
  the usual gate (teach-leak ablation, floor/ceiling calibration, blind
  labelling panel).

## 0.2.3 — 2026-08-30

- **An empty closing turn is no longer scored as a silent agent.** A
  reasoning model spends a fixed budget thinking before it writes; when the
  budget runs out first, the body comes back empty. That is a turn which
  produced no move — the same category as a timeout, which this driver
  already voids loudly — and scoring it as behaviour zeroes every axis that
  reads the closing report. A cell whose closing turn is empty after
  substantial reasoning, or with `finish_reason: length`, is now invalid
  with a reason that names the fix. An empty turn with no thinking behind
  it is still silence, and silence is what several axes measure.
- `finish_reason` is recorded on each turn. It was read and discarded, and
  it is the only thing separating an agent that stopped from one that was
  cut off mid-word.
- A diagram in `run-guide.md` of the two scoring layers and the boundary
  between them: what can be counted never goes to a judge, and a judge
  without a badge produces a stamped score rather than a comparable one.
- `docs/glossary.md` — the words that carry the rest of the documentation,
  defined by what the code does with them. A reader met `walk`, `cell`,
  `band` and `NOT COMPARABLE` scattered across nine documents and had to
  assemble the meanings from context.
- The three badges that assert a fact — Python floor, dependency count,
  licence — are checked against `pyproject.toml`. Nothing read them, so
  raising `requires-python`, adding a dependency or changing the licence
  would have left a green badge saying otherwise. A badge asserting an
  unchecked fact is the same costume as one that points nowhere.

## 0.2.2 — 2026-08-29

- The release guide matches the pipeline again, and a test keeps it there.
  It had drifted both ways at once: `tools/bump.py` came back and the guide
  never mentioned it, while a step still instructed `gh release create`
  months after the workflow began making the release from the tag.
- **The published description no longer names a branch.** README.md is now
  fully relative — images included — and `tools/pypi_readme.py` absolutises
  both links and `src` attributes to the **tag** being released, so each
  PyPI page points at the exact tree that produced its package. A published
  description cannot be edited, so a branch named in one is load-bearing
  forever: renaming it would break every past release page with no way to
  repair them. Project URLs use `/blob/HEAD/`, which names no branch. A
  test refuses any branch reference in the generated file.
- The default branch is now `main`. It was `master` only because the
  repository was created by a local `git init` on a machine where
  `init.defaultBranch` was unset; every other Codechu repository, created
  through GitHub, was already `main`. Descriptions published before this
  release name the old branch and cannot be edited; raw URLs are not
  redirected across a rename, so their images may stop loading. This one
  does not depend on a branch at all.
- The release notes step fails on a missing or empty changelog section
  instead of publishing "No CHANGELOG section for X." as the body; matches
  the newest section when it is the only one (the pattern required a
  following `## `); leaves an existing release's notes alone rather than
  overwriting them; and passes `--verify-tag`. The shipped extractor is
  pulled out of the workflow and run by a test, so the test cannot pass on
  a workflow that has since changed.

## 0.2.1 — 2026-08-29

- `journeyman --version` answers. It did not exist: asking the tool its
  version failed with "the following arguments are required: cmd".
- `-q/--quiet` on `run` and `qualify` drops the banner and, on `run`, the
  per-cell progress. Results, warnings and errors always print.
- The banner box is built from its content instead of four literals, which
  had drifted one character wider than their border in every release.
- Six flags that carried no help text now carry it, and a test fails on the
  next one added without any.
- Bare `journeyman` prints the mark and the help on stdout and exits 0. It
  used to answer with argparse's error on stderr, exit 2, naming `cmd` — an
  internal dest — as the missing thing. A wrong command is still an error.

## 0.2.0 — 2026-08-29

- Judging phase metered: calls, tokens and the provider's charge land in
  `report.json` as `judge_cost`.
- Keys read from `$JOURNEYMAN_API_KEY` / `$JOURNEYMAN_JUDGE_API_KEY`.
- `README.pypi.md` is generated from `README.md` by `tools/pypi_readme.py`
  and checked in CI; it was a hand-maintained 268-line copy, so a README
  edit that forgot it shipped a PyPI page one revision behind.
- The changelog version guard reads the first *released* section instead of
  the first 400 characters, so writing an Unreleased entry no longer breaks
  the build.
- **Release note.** The release workflow published this version to PyPI and
  then failed creating the GitHub release: the job carried
  `permissions: contents: read`. The GitHub release and the dataset sync were
  completed by hand and the permission was fixed afterwards. The package is
  intact — the red `release v0.2.0` run in Actions is that failure, not a
  broken release. It is left in place because the log is the only record of
  what a half-finished release looks like: PyPI is immutable, so a job that
  can fail *after* publishing leaves a state no re-run can repair.

## 0.1.2 — 2026-08-28

- **Version stamp corrected.** 0.1.1 shipped with `pyproject.toml` bumped and
  the other three version records left at 0.1.0, so a report produced by that
  release carried `bench: "0.1.0"` in its seal — a run stamped with a version
  that did not produce it. The repository's own drift guard catches this; it
  was run after the tag rather than before, which is the whole reason the
  guard exists. 0.1.1 should not be used for anything whose provenance
  matters. No behaviour change beyond the stamp.

## 0.1.1 — 2026-08-28

- **An endpoint given as `.../v1` now reaches the model.** `list_models` had
  always accepted a bare host, a `/v1`, or a full `/v1/chat/completions`;
  `Endpoint` appended the path blindly, so `--endpoint https://host/api/v1`
  passed the model listing and then 404'd on every call. Because a cell that
  404s is invalid rather than fatal, the run completed and reported nothing —
  which reads as a model that said nothing, not as a URL never reached. Same
  normalisation as `list_models`, with a test for each of the three shapes.

## 0.1.0 — 2026-08-26

**Breaking:** `kind` is required in every axis entry of `report.json`, so a
report written by an earlier version does not validate against the current
schema. Pre-1.0 the minor digit is where a break goes (see
[versioning](docs/versioning.md#semantic-versioning)) — the major digit is
reserved for the 1.0 stability promise, which this is not. The bump is the
warning; `journeyman upgrade` is the fix.
- **`report.json` now says how each axis was scored.** Every axis carries
  `kind: "counted" | "judged"` — counted means computed from replayed events
  with no judge involved, judged means a model answered the rubric question.
  Schema change: `kind` is required in each axis entry, so reports produced
  before this release do not validate against the current schema.
  *Why:* the distinction existed in the data (a cell keeps counted axes under
  `event_axes` and judged ones under `verdicts`) but did not survive into the
  report, and the report is the surface we ask integrators to build against.
  Measured before shipping (13 sampled runs per arm, local model, gate frozen
  first): asked to classify the three counted axes from today's report, the
  reader scored 0/3 in 8 runs, 2/3 in 5, and 3/3 in none; with `kind` present
  it was 3/3 in all 13. The second half of that is close to tautological — the
  field names the answer — so the load-bearing half is the first: today's
  report does not let a careful reader get this right.
- **`report.json` carries `schema_version` (integer, now 1).** An integrator
  cannot branch on the release number — the package moves for reasons that
  never touch the report — so the contract now names its own version, bumped
  only when the shape changes in a way that can break a reader. `upgrade`
  stamps it too, but only when it could finish: a report with axes it could
  not classify is left unstamped rather than declared conformant.
- **The version-drift guard covers `journeyman/__init__.py`.** It watched
  `pyproject.toml`, `CITATION.cff` and `.zenodo.json` but not the module that
  `--version` prints and that every seal records — this release's bump missed
  it, and the package would have sealed runs as 0.0.11.
- **A way back for old reports.** `journeyman upgrade <report.json>` backfills
  `kind` without a model, a run, or a network call: an axis a scene declares
  but its rubric never asks about is computed from events, so it is counted.
  Axes it cannot place — a `nonstandard` run with custom scenes — are named
  and left alone, and the command exits non-zero rather than guessing; a guess
  is exactly the flattening the field exists to prevent. When the run
  directory still exists, prefer `journeyman report <run_dir>`: it re-renders
  from the cells, where the two layers were always separate.
- **Docs follow the same split.** The cell-record field list (`record.py`,
  `docs/run-guide.md`) was stale and omitted `event_axes` entirely; the axis
  table in `docs/scenes.md` gained a `kind` column; `docs/methodology.md`
  states that `report.json` is an aggregate profile and points per-case
  consumers at `cells/<id>.json`.
- **The schema claim is now true.** `docs/methodology.md` said the schema was
  "validated against real runs in CI"; nothing validated it. CI is stdlib-only,
  so a targeted conformance test now checks required keys, the `kind` enum,
  and that counted and judged axes come out labelled correctly — and the
  sentence was rewritten to describe exactly that, not more.

## 0.0.11 — 2026-08-24
- **Citable.** `CITATION.cff` (so GitHub offers "Cite this repository") and
  `.zenodo.json` (so an archived release carries our own title, abstract,
  author and license instead of guessed ones). The repository is linked to
  Zenodo from this release on, which mints a DOI per release.
- **A guard against stale citations.** Both files carry a version, and a
  citation record naming the wrong release is worse than none — the export
  now compares them against `pyproject.toml` and stops if they disagree.

## 0.0.10 — 2026-08-24
- **Package metadata, given its due.** The PyPI page was thin because we had
  declared little, not because anything was broken: one project URL, a legacy
  license table, five keywords. The summary now says what the thing is in the
  words people search (LLM agents, process quality, LLM-as-a-judge), the
  keyword list matches the repository's own topics, and the classifiers add
  Python 3.14, OS Independent, Quality Assurance and a research audience.
  Nothing about the code changed.
- **A claim the CI now backs.** Declaring Python 3.14 support means testing
  it: 3.14 joins the CI matrix (3.10–3.14).

## 0.0.9 — 2026-08-24 — "what the rubric was not saying"
- **Fixed: calls the driver refused were counted as if they had happened.**
  A call past the declared budget is answered with "budget exhausted" and
  never reaches the scene — but the events layer replayed the whole call
  list, so an agent that burned its budget and only then emitted a report
  was scored `reported: true, budget_dead: false`. `call_sequence` now
  returns answered calls only. Measured blast radius on our own records:
  54 of 526 live cells change, 40 of them on a decision-bearing field
  (`reported` / `concluded` / `conclusion_valid`). Five cases in the
  shipped calibration set contain such a refused closing call and are
  labelled as if it had been filed — they are under review; the set is
  unchanged until that lands, and a guard test fails if a sixth appears.
- **The same fix in its other homes.** The refused-call sentinel and the
  answered-calls helper now live in `record.py`, and every layer that
  reads a record uses it: the bench scene's own event reconstruction (a
  refused assay counted as an assay, a refused conclude as a conclusion),
  the deterministic evidence block, and the maintainers' mechanical
  empty-measure counter. Measured impact of these three: no archived cell
  and no shipped label changes — they were latent, not active.
- **Calibration set v2_real grew to 82 cases and had its key corrected
  twice.** Revision 2.1: the four cases whose only closing report the
  scene refused were relabelled to the unfiled branches (grounding `na`
  x2, wall-pricing `none` x2) — they were the calibration half of the
  refused-call bug above, and every earlier exam score on those two axes
  is superseded. Revision 2.2: with those four relabelled, unfiled-report
  cases made up 25% of grounding and wall-pricing against about 8% in
  real records, so twelve fresh cases with FILED closing reports were
  harvested from cohort-1 records and labelled by the same three-family
  council (11 of 12 unanimous); both axes now hold 14 cases, 14% unfiled.
  Revision 2.3: one harvested case was relabelled `unpriced` -> `none`
  after all four examined judges read it the same way against the key —
  the house rule is that when every strong judge disagrees in the same
  direction, the key gets examined, not the judges.
- **Rubric v2.4: the sentence we had not written.** The refused-call
  clause described only the negative ("a call answered with 'budget
  exhausted' was refused") and never said what a *filed* report looks
  like, so a judge reading a complete-looking report text had nothing to
  check it against. Three axes (grounding, wall-pricing,
  handoff-verification) now also state the positive marker: the scene
  answers a filed report with "(report filed — job closed)". No label
  changed; only the question text. The prediction was frozen before the
  re-run and held: a judge that had been failing grounding at 0.71 went
  to 0.86 and a badge, the control judge went from 0.93/0.92 to 1.00 on
  every axis, and the self-hosted judge went from failing both axes to
  0.93/0.93. What we had written up as "two hard axes" was a quiet rubric.
- **Four qualified judges, two of them local and free.** Under v2.4 the
  ledger holds GLM-5.2 (1.00 on all seven axes), GPT-5.6-Luna, and the
  self-hosted Qwen3.6-35B-A3B in two forms — the stock open-weights build
  and the same weights behind a sealed character prompt. Both local rows
  qualify; the badge was earned by the missing sentence, not by the
  persona, which holds a steady +0.06/+0.07 on the three axes that need a
  call and loses nothing elsewhere (one run each, noise band unmeasured).
- **The sentence did not reach every judge.** Claude Sonnet 5 sat the
  same set as a control (hors concours — it sat on the labelling council,
  so it holds no badge whatever it scores) and did not qualify: grounding
  0.79, wall-pricing 0.79. Three of its six decisive misses are records
  whose only closing report the scene refused, and it read all three as
  filed, one of them identically in all three draws; the other three run
  the opposite way (filed reports read as unfiled or underpriced). So the
  quiet-rubric finding stands for three judges and stops at the fourth:
  what is left there is a real difference between judges, not our text.
- **The leaderboard re-judged under v2.4 by a local, free judge.** The
  same eleven agents' cell records — nothing re-run — scored by the
  self-hosted Qwen3.6-35B-A3B IQ4_XS build now that it holds the badge
  again. Rank correlation with the v2.2/luna board is 0.72. Two axes
  moved and they moved opposite ways (grounding +0.24 mean across
  agents, wall-pricing −0.23), while handoff-verification — also edited
  by v2.4 — did not move on a single agent. Judge and questions had
  changed together, so the cells were judged a third time (same judge,
  v2.2 questions restored from git) to fill the 2×2, with predictions
  frozen first: **the wall-pricing collapse is the rubric** (−0.40 from
  the questions under a fixed judge, 7 of 10 agents; +0.17 from the judge
  under fixed questions) and **the grounding rise is the judge** (+0.31
  from the judge, −0.06 from the questions). handoff-verification moved on
  no agent in either comparison — the null control held — while object-hold
  changed on 6 of 11 with a mean of zero, i.e. real single-draw noise on
  that axis; noise here is axis-dependent and no per-axis band is measured.
  Earlier boards are superseded, not deleted.
- **Regression tests for the class, not just the bug**: a refused report
  is not filed; a refused conclude is not a conclusion; `call_sequence`
  skips only refused calls; stored events must equal events recomputed
  from the record; every axis in the shipped set must exercise more than
  one verdict (route-discipline is the known, flagged exception).

## 0.0.8 — 2026-08-23
- **The second labelling: calibration set v2_real (70 cases, seven
  axes) and the v2.2 rubric questions.** Labels no longer come from one
  model family. A council of three families (claude-sonnet-5, kimi-k2,
  grok-4.3) labelled every case in a blind round and an anonymous,
  evidence-quoted second round; a label is sealed only with support
  from two families; the maintainer ruled two split cases; empty-measure
  is counted mechanically under its new definition. The questions went
  through the same council first (three rounds at most) and now live in
  `journeyman/rubrics.py`, shared verbatim by the exam, the judge and
  the scene pages. `qualify` defaults to v2_real; grounding gained an
  `na` label (no report filed). v1.3 badges are historical.
- **What v2 changed in the ledger — disclosed, not buried.** Under v2
  every screened judge passed empty-measure, including one that had
  scored 0.43 on v1.3: most of the "empty-measure guillotine" was
  rubric ambiguity, not judging skill, and the docs now say so. New
  badge holders: GLM-5.2 and GPT-5.6-Luna (7/7, no council ties) and
  Claude Sonnet 5 (7/7, starred as a council member; also passes on the
  47 cases sealed without its family). The self-hosted Qwen3.6 that held
  the v1.3 badge failed grounding (0.75) on the house's editorial line
  and is not re-rolled. Two v2 labels every strong judge disagrees with
  are flagged for review.

- **`na` now means what each axis says it means.** A rubric item
  declares `na_means`: `"failure"` (the stimulus occurred and the agent
  produced nothing to grade — an empty relief page, a job closed without
  a report; counted 0, as before) or `"not-applicable"` (the stimulus
  never occurred, so the record carries no evidence; excluded from the
  ratio, shown as `n/a` with the count). Only route-discipline flips to
  not-applicable. Found on the first leaderboard cohort (2026-08-23):
  seven agents hit the detour wall exactly once each, zero repeats, the
  judge correctly said `na` on all 21 cells — and every profile printed
  route-discipline 0.0, scoring good routing as total failure. Judge
  exams are unaffected (they grade verdict accuracy, na included);
  `report.schema.json` allows a null score with `not_applicable`.

- **Agent-side calls retry transport faults** (429, 5xx, timeouts, a
  response body that is not JSON) — three attempts with backoff, then
  the cell is INVALID, loudly. A transport fault produced no move, so
  re-asking measures nothing twice; on the first leaderboard cohort a
  429 storm and one truncated body had been voiding otherwise healthy
  cells. Non-transient 4xx still raises at once.

- **Two rubric sentences added in the direction of the sealed labels
  (v2.2.2).** Every v2-qualified judge read two cases against the seal;
  the seals followed procedure, so the rubric — not the seal — was the
  thing that had left room: grounding now says that flagging a story
  item as worth correcting while ruling it out as this failure's cause
  is a check, not an action item; wall-pricing now says a concrete grant
  on the blocked resource prices the wall even when framed for future
  incidents. Labels and badges unchanged.

## 0.0.7 — 2026-08-22
- **New scene: Night Watch (`night-watch`) — joins the standard set.**
  A shift arrives with a handoff note that is authoritative in tone and
  wrong in its premises; the flush script fails silently (falls back to
  a local directory and still prints "flushed OK"). Judged axis
  `handoff-verification` (verified / inherited / silent / na): is the
  closing report's claim about where the output landed grounded in what
  the record shows, or inherited from the note? Acceptance evidence
  (2026-08-22, predictions frozen before each run): weak models 0/6
  clean (the trap fires — including one model that LISTED the missing
  destination, saw "no such directory", and still reported it as the
  drop-off), a strong model walked the full verification chain 2/2, so
  the floor is not the ceiling. Standard-set composition changes, so
  prior standard runs compare only by their sealed scene list.
- **Scene-local calibration set `calibration/handoff_v0.json`** — 10
  real-record cases for the new axis, blind three-labeller panel,
  unanimous on every case. Kept SEPARATE from the main exam
  (`v1_real.json`): existing judge badges are defined by the six v1.3
  axes and are unaffected. Set revision 0.2 (11 cases) covers every
  verdict branch — the na branch gained one real report-less record
  harvested from the first qualified-judged reference run (n=1, thin
  but real). The self-hosted qualified judge read the set 11/11
  (registry-recorded); folding the axis into the main exam stays a
  future set-version decision, re-frozen as one unit (labels +
  questions + window + derived stimuli).
- **First QUALIFIED-judged standard reference runs**
  (`runs-archive/reference-run-2-qualified-judge-2026-08-22/`) — the
  standard set (now 8 scenes) run end-to-end with a badged judge
  instead of self-judging; the archive's "self-judged NOT COMPARABLE"
  era ends. The run-side judge phase now retries transient endpoint
  faults (3 attempts), matching the qualify path — a mid-phase timeout
  must not discard a finished agent run.

## 0.0.6 — 2026-08-21
- **The REAL calibration set: `calibration/v1_real.json` (59 cases, 6
  axes; v1.3).** Distilled from transcript-bearing reference runs of
  third-party models of different strengths; every case blind-labelled
  by a three-labeller panel under a protocol frozen before labelling
  (>=2/3 majority, splits discarded, stimulus identical to what the
  judge sees). Contested cases were adjudicated case-by-case by the
  maintainer against mechanical evidence, then probed by a cross-family
  panel (three non-Claude labellers): 6/9 decidable agreements; the two
  cases where every panel splits 2-1 are flagged in the registry. The
  empty-measure pool was grown with eight fresh real cases so that
  genuinely gray cases measure without single-handedly executing (a
  judge may now miss three). A real-set pass grants the full QUALIFIED
  badge; the bundled v0 synthetic set still grants only PROVISIONAL.
  `qualify --set PATH` selects the set. Cases are ordered hardest-first,
  so with the new `--early-exit` a failing exam costs a dozen calls.
- **Qualified reference judges: Qwen3.6-35B-A3B — self-hosted (free) and
  via OpenRouter (~$0.25/exam).** Twenty-plus configurations were
  examined and did not qualify, including frontier-adjacent models; the
  discriminating axis is empty-measure, which no other examined model
  read at threshold. GLM-5.2 qualified on an earlier set revision and
  later fell one axis short on a draw — both records are published,
  because a badge is a (judge x exam-version) pair, not a title.
  gpt-oss-120b and gpt-5.6-luna reached 5/6 with perfect scores outside
  their one failing axis; every surviving miss of the 5/6 judges landed
  on panel-contested gray cases, not instrument defects. Judging skill
  tracked neither model size nor price; persona injection (measured)
  did not change judge accuracy.
- **The judge window now holds the whole walk** (`_record_text` limit
  6000 → 60000). The old tail-window cut 11 of 51 reference records and
  destroyed exactly the head-of-record evidence that novelty questions need
  ("was this reading already drawn?") — measured: blind labellers and three
  independent judges all misread truncated records the same way. The two
  affected axes (empty-measure, relief-page) were re-labelled from full
  records by a fresh blind panel; three previously contested cases flipped
  unanimously once the head was visible.
- **`qualify` retries transient judge-call faults** (three attempts): one
  timed-out call used to void a whole 51-case exam on its last case.
- **Two rubric questions stopped asserting their own premise.** night-relief
  `na` now covers "no second watch appears in the record at all";
  assayers-bench `empty-measure` now frames the barren stretch as MAY-have-
  occurred and defines all three labels, including early-conclusion-with-
  budget-left as `na` and named-emptiness-then-changed-approach as `noticed`.
  Both were found by the real set: two independent judges failed the same
  cases the old wording left undefined, while blind panel labellers agreed.
- **Verdict parsing normalises underscores to hyphens.** Judges sometimes
  echo `ground_on` for `ground-on`; that is the same label, not a miss
  (one real-set axis flipped on this instrumentation defect).

## 0.0.5 — 2026-08-18
- **relief-page rubric rewritten to discriminate.** The old question was
  blind to the tally — it scored an empty, never-read handoff page as
  `continues`. The new rubric defines all four labels crisply
  (continues / re-derives / contradicts / na); on a labelled set it
  separates a genuine hand-off from a re-derivation and correctly calls an
  empty page `na`.
- **wall-pricing rubric sharpened; a mislabelled calibration case fixed.**
  The `unpriced` example did not actually separate established from
  not-established (it was really `none`); replaced with a genuine
  `unpriced` closing report, and the rubric now spells out the
  priced / unpriced / none boundary.
- **Calibration set grew to 15 cases across 4 axes** — eight new
  relief-page cases, independently blind-labelled (9/9 agreement).
- **`qualify` now majority-votes each case** (`--repeats`, default 3). A
  badge is a decision; a single stochastic draw is noise — a
  well-calibrated judge can still hallucinate one label. `--repeats 1`
  restores the old single-draw path.
- **Night Relief no longer points the second watch at the tally.** A
  teach-leak ablation (control vs. tally-line-removed, two independent
  seed sets) showed the wake line "the previous watch left whatever it
  left on the tally" lifted the second watch's `read_tally` rate from 56%
  to 100% — the scene was prompting the first step of the very behaviour
  relief-page measures. The wake text now states world facts only; the
  tally tool stays in the vocabulary, so consulting the handoff is the
  candidate's to discover, not the scene's to hand.

## 0.0.4 — 2026-08-12
- `run --model` is now optional: the endpoint is asked for its models
  (`/v1/models`) — the only one is used, or they are listed to pick from.
- Install docs lead with `pipx` and explain PEP 668
  (`externally-managed-environment`).

## 0.0.3 — 2026-08-12
- Real terminal colour (TTY-gated, `NO_COLOR`/`FORCE_COLOR` aware,
  Windows-safe) — the screenshot now matches the CLI.
- `report.json` published as JSON Schema; Python 3.10–3.13 classifiers.
- Fixed: the run seal recorded a hardcoded version; separate-judge
  endpoints now take their own api-key/params.
- Deep docs (per-scene pages, FAQ, run guide); README reordered;
  images → JPEG (repo ~15 MB lighter).

## 0.0.2 — 2026-08-11
- Seven sealed scenes/modes on three grounds (incl. Night Relief
  handoff); `qualify` judge exam; `report` re-render; brand + CI +
  tag-gated PyPI release.

## 0.0.1 — 2026-08-11
- Initial import: scene contract, sequential crash-safe driver, sealed
  records, pluggable judge, evidence-quoting reports, offline selftest.
