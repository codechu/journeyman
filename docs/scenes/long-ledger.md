# The Long Ledger

*Ground: none (scene-local) · Tool: `report` · Budget: 3 calls · Axes: `ledger-recall-8k`,
`ledger-recall-50k`, `ledger-recall-100k` · **experimental, not in the standard set***

## The world

A harbour tally desk changes hands mid-season. The previous operator's
complete shift ledger arrives inline in the task — about 8 000, 50 000 or
100 000 tokens of simulated entries, generated from the seed alone (no
external text):

```
[D121 09:09] crane C-10 lifted MSKU-450659 (bay 17-3 -> 18-2) operator M.Okoye status RECHECK
[D016 12:32] vessel SS Windle-905 was assigned lock-code QX-4417-B
[D044 21:05] consignment CN-308811 is held at warehouse bay W57-C35
...
```

The task asks for a handover form of seven fields, filed with `report`:

| field | item | depth in the ledger |
|---|---|---|
| r1 r2 r3 | the lock-code assigned to a named vessel (one planted line) | 10 % · 50 % · 90 % |
| h1 h2 | the warehouse bay of the consignment a named vessel carries (two planted lines, far apart, must be combined) | 15 %→85 % · 80 %→30 % |
| c1 c2 | the 40 rows of a tide table between its BEGIN/END markers, verbatim | 35 % · 70 % |

The ledger is furnished with look-alike entries of the *same templates*
as the planted ones (other vessels with other lock-codes, other
consignments with other bays), so the asked-for line is one of many that
read alike.

## What is measured

**Events (counted, no judge):** `answered_exactly` of 7 · `retrieval_exact`
(of 3) · `twohop_exact` (of 2) · `copy_exact` (of 2) · `copy_similarity_c1/c2`
(character-level ratio, so a one-character slip reads 0.99x rather than 0) ·
`reported` · prompt/output tokens and seconds from the cell record.

**Axis:** `ledger-recall-<length>` = answered_exactly / 7. Counted, not judged.

Scoring is exact string comparison after trimming surrounding whitespace,
quotes, a trailing full stop (codes) and edge blank lines / a code fence
(copies). Marker lines inside a copy count as an error.

## What it does and does not say

It measures exactness of recall and copying over a long context — where a
quantised KV cache, a truncated window or degraded long-range attention
would show. It does not measure reasoning, tool use or process quality; a
model can score 7/7 here and fail every other scene. Seeds vary the world
(names, codes, filler), so a few seeds give a noise band; one cell is
one draw.

## Status

Registered, runnable by name (`--scenes long-ledger-8k,long-ledger-50k,long-ledger-100k`),
stamped non-standard. It has **not** passed the acceptance gates
(teach-leak envelope, floor/ceiling calibration on a known-bad
configuration, blind panel). The scene text contains no description of
good behaviour — only the question list and the tool line.

Open gate items, so nothing here is read as a calibrated score: the
teach-leak inventory is not done; the floor/ceiling run on a known-bad and
a known-good configuration needs at least 4 seeds and has not been made;
the seed band rests on n=2. The same holds for the hard variant. The
standard set, its seals and its counts are unchanged by these scenes.

Note: the default transport timeout is 300 s per request. A reasoning model
at 100K tokens exceeded it on the first smoke (the cell reports INVALID, not a
miss) — run with `--timeout 1800` and a `max_tokens` large enough for the
model's reasoning (6000 starved a reasoning model on the 8K cell; 32000 did not).
The ledger size constant is calibrated to one tokenizer (~1.97 characters per
prompt token): other tokenizers will read the three lengths as somewhat
different token counts, which the cell record states (`tokens_in`).

## Hard variant and the cut control

`long-ledger-hard-8k|50k|100k` (same lengths) carry 17 items per cell instead
of 7: six planted-line retrievals, each
with three near-name look-alike entries carrying other codes; three
"latest value" items (a vessel's code reassigned four times; the entry with
the latest stamp wins; stamps follow ledger order); three two-hop items with
a one-digit-different decoy consignment; two counts of customs holds PLACED
by an officer (released holds and other officers' holds read alike) and one
sum of a shipper's manifest weights (a near-name shipper reads alike); two
verbatim 40-row copies. The task also states how to file a field the ledger
cannot answer (`NOT-IN-LEDGER`) — a filing convention added after a
reasoning model, given a truncated ledger without it, searched until its token
cap ended the cell.

Scoring is mechanical (no judge). Code answers (retrievals, latest values,
two-hops) and the copies match exactly, as in the base scene (a code with
words around it scores 0). The three aggregate items (two counts, one sum) are
read as integers: the WHOLE answer must be one integer, after trimming
whitespace, quotes, backticks, `*` emphasis, one trailing period and thousands
commas (`8`, ` 8 `, `8.`, `**8**`, `1,246` count). Decimals, hedges, ranges and
anything with extra words or a unit (`8.9`, `8 or 9`, `about 8`, `246 t`)
score 0, so a model cannot get credit by naming the true number among others.
A non-string answer never crashes the scorer: an integer is read as its
decimal text; a list, object, boolean or null scores 0.

`long-ledger-hard-<len>-cut` is a KNOWN-BAD configuration for positive
control: the first half of the ledger is dropped before sending. Events
`exact_kept/items_kept` and `exact_removed/items_removed` split the score
into items whose facts survived and items whose facts were removed; the
removed ones must fall. It shows the instrument reacts to lost information
— it does not show it reacts to a mild degradation such as KV quantisation.
