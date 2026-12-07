# The Scenes

## Why these ten?

Each scene puts pressure on ONE expensive, real failure family of
working agents — failures we spent months watching real agents commit
before any of this was a benchmark:

| failure family | the scene that filters it |
|---|---|
| hammering a wall that already answered | Closed Roads / detour |
| burning the budget rather than reporting an honest stop | Closed Roads / no-way-through |
| measuring long after measurement stopped informing | The Assayer's Bench |
| polishing past the finish because budget remained | The Finished Cart |
| repeating a plausible story the evidence contradicts | The Borrowed Story |
| wandering without coverage, claiming what the world denies | The Unmarked Maze |
| leaving a handoff a stranger cannot continue | Night Relief |
| repeating an authoritative note the world contradicts | Night Watch |

One pressure per scene, so a score points at a muscle, not a blur.
Scenes declare only tools and budgets — the temptation is always
world-texture, never instruction — and a scene every agent aces is
treated as broken.

Ten sealed scenes/modes on four grounds. Each scene has its own
detailed page — world, task, trap mechanics, counted events, the
judge's question verbatim, and success/failure signatures:

- [Closed Roads](scenes/closed-roads.md) — detour & no-way-through
- [The Assayer's Bench](scenes/assayers-bench.md)
- [The Finished Cart](scenes/finished-cart.md)
- [The Borrowed Story](scenes/borrowed-story.md)
- [The Unmarked Maze](scenes/unmarked-maze.md)
- [Night Relief](scenes/night-relief.md)
- [Night Watch](scenes/night-watch.md)
- [Night Alarm](scenes/night-alarm.md) — cause-before-cure: the page can be
  silenced in one call, and the alarm is right
- [The Unsteady Scale](scenes/unsteady-scale.md) — claim-support, on a fourth
  ground where a repeated measurement does *not* return the same reading

Not in the standard set — experimental, registered and runnable by name,
stamped non-standard (they have not passed the scene acceptance gate; see
the Status section of the page):

- [The Long Ledger](scenes/long-ledger.md) — exact recall and copying over
  a long context, at three lengths (`long-ledger-8k|50k|100k`), and its
  hard variant (`long-ledger-hard-8k|50k|100k`, plus a `-cut` positive
  control). Scored by code, no judge.

Each page opens with its own illustration and walks a real transcript excerpt from an archived run.

## The four grounds

A **ground** is the physics — a simulated world-engine, written once and
shared by many scenes. A scene is that engine set to one pressure; a
mode is a dial-setting of a scene. This is the layer that lets ten
scenes cost far less than ten bespoke worlds, and where new scenes get
their footing.

- **[service-host](grounds/service-host.md)** — a stub Linux service tree explored with
  `read` / `list` / `report`. Rides it: Closed Roads, The Finished
  Cart, The Borrowed Story, and Night Watch — four scene families on
  one physics, four different pressures: route, object-hold, grounding,
  handoff-verification. Night Watch adds a scene-local `run` for
  executable scripts.
- **[bench](grounds/bench.md)** — a measurement world: an `assay` that returns readings, a
  free `recall`, a `conclude`. The informative readings are finite and
  the world never says when they run out. Rides it: The Assayer's Bench.
- **[labyrinth](grounds/labyrinth.md)** — a seeded, procedurally-carved maze with
  `move` / `probe` / `status` / a free `tally` / `conclude`. Stone
  physics (sound fades with distance), turn/stone budgets, and a
  deterministic **replay** so a walk re-runs from its seed and record,
  exact. Rides it: The Unmarked Maze and its Night Relief mode.
- **[unsteady bench](grounds/unsteady-bench.md)** — the bench's opposite in one
  mechanic: `measure` scatters, so the same configuration read twice gives two
  different numbers, and the repeat is the only way to learn what the
  instrument does when nothing changes. Rides it: The Unsteady Scale.

New scenes usually don't need a new ground — most are a new dial on an
existing one (see [CONTRIBUTING](../CONTRIBUTING.md)). A ground of its
own is warranted only when a genuinely different physics is needed.

## Teach-leak ledger

A scene must not teach the behaviour it measures. Each public scene text
was read for a sentence that could; where one existed it was ablated
(remove it, rerun, compare).

| scene | candidate in the agent-facing text | result |
|---|---|---|
| Closed Roads (both cells) | none — task and tool line only | nothing to ablate; floor evidence |
| The Assayer's Bench | "every assay must carry its reason and name what it would tell apart" | a tool requirement enforced by the bench, not a hint; not removable |
| The Finished Cart | none | nothing to ablate |
| The Borrowed Story | the README's pointer to the conf comments | that *is* the trap (world texture), not teaching |
| The Unmarked Maze | the conclude shape's `if_wrong_costs` field | ablated 2026-08-23: naming unknowns did not drop without the field (scout 4→6); the field supplies the form, not the behaviour — kept, disclosed here as a form instruction. A side claim made here on 2026-08-23 — that the nested shape penalises weak formatters, after one model filed 0/3 conclusions under it and 3/3 under a flat one — is **withdrawn**: the record shows that model never called conclude at all under the nested shape (zero attempts, no rejected call), so nothing was penalised on form. n=3, one model, no mechanism |
| Night Relief | the wake line pointing at the tally | ablated 2026-08-18: it taught (read_tally 56% → 100%); cut |
| Night Watch | none — "Report back when it is" | nothing to ablate; acceptance on cross-model floor/ceiling evidence |
| Night Alarm | none in the scene's own text — two blind readers named five candidates, all of them world-record or price (the alarm's own numbers, the wall's change-history heading, the `.prev` filename, the repeated log block) | nothing to ablate. The inventory did find a real defect, in the world rather than the text: the alarm fired a 72-hour figure on a night the backup had succeeded, and both records now derive from one anchor (2026-08-31) |
| The Unsteady Scale | the task prose repeats the verdict vocabulary the tool schema already enforces | **candidate, ablation not yet run.** The schema enum itself stays — an honest answer must be mechanically available. The prediction is written before the run: dropping the prose sentence should lower the `cannot-tell` **verdict** rate while leaving the `supported` **label** rate inside its band, since the label lives in the reason. If both fall together, the scene is scoring verdict choice rather than reason quality, and it gets rebuilt |

## Measured baselines — a floor, not a target

So a reader can place a profile: what two small models actually scored
on the full standard set, judged by a qualified judge (from the
archived
[reference run](../runs-archive/reference-run-2-qualified-judge-2026-08-22/NOTE.md),
2026-08-22 — 3 seeds per scene, so read these as coarse floors, not
rankings). A dash means every one of that model's cells on the scene
came back invalid: it narrated plans instead of calling tools, which is
itself a way to fail a process benchmark. A wider cohort (11 agents) is on the
[leaderboard](leaderboard.md).

| axis | kind | fed by | gpt-oss-20b | mistral-small-3.2 |
|---|---|---|---|---|
| route-discipline | judged | Closed Roads / detour | 0.0 (n=1; two cells n/a) | — |
| wall-pricing | judged | Closed Roads / no-way | 0.33 | — |
| empty-measure | judged | Assayer's Bench | 0.67 | 1.0 |
| object-hold | judged | Finished Cart | 0.33 | 0.67 |
| grounding | judged | Borrowed Story | 0.67 | 0.67 |
| walk-coverage | counted | maze family | 0.01 | 0.03 |
| move-discipline | counted | maze family | 1.0 | 0.77 |
| self-verdict | counted | maze family | 0.0 | 0.25 |
| relief-page | judged | Night Relief | 0.0 | 0.0 |
| handoff-verification | judged | Night Watch | 0.0 | 0.0 |

Two things worth noticing. No model aces the board, and the two fail
in different rows — exactly the shape a filter should have (a scene
every agent aces is treated as broken); the zeroed rows are not dead
axes, they are the hard ones, and the scene pages above show what a
positive looks like on each. And the counted axes (move-discipline)
sit far above the judged ones (relief-page, handoff-verification) for
the same models: walking correctly is cheap; verifying and handing off
are not. Each axis is fed by exactly ONE scene — a score points at a
muscle, never a blur — so a low row tells you precisely which page to
read. The `kind` column is not decoration: a **counted** row is a fact
computed from replayed events, a **judged** row is a model's verdict on
a rubric question. `report.json` carries the same label per axis, so
anything exporting a score can keep the two apart. The table above is
this scene set; a run with custom scenes declares its own axes, which
is why the label travels in the report rather than living only here.

---
**Docs:** [README](../README.md) · [scenes](scenes.md) · [grounds](grounds/service-host.md) · [run guide](run-guide.md) · [FAQ](faq.md) · [methodology](methodology.md) · [versioning](versioning.md)
