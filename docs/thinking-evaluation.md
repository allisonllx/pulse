# Does Qwen thinking improve Pulse?

**Keep thinking off by default.** The budgeted run produced a better question for running clubs and found an interesting shopping workaround. It yielded no additional verified comparisons. The verifier still rejected the known-good control.

| Measure | Thinking off | Budgeted thinking |
| --- | ---: | ---: |
| Verified comparisons | 0/3 | 0/3 |
| Supported factual entries in new drafts, editorial review | 3/6 | 3/6 |
| Original claims with correct source and exact span, fixed-draft replay | 1/6 | 1/6 |
| Generated tokens across the seven end-to-end steps | 583 | 2,356 |
| Ollama decoding time | 179.39 s | 624.11 s |
| End-to-end time with queueing and retrieval | 12.5 min | 58.1 min |

Wall time includes other local jobs and overlapping controls. Token counts are the more reproducible measure of extra work. The table excludes failed native attempts and separate verification tests. No candidate was published.

## What changed

This is a paired follow-up to the [focused experiment](reasoning-results.md). I replayed the earlier run with generation requests blocked and matched every field except timing. The 22 December 2026 data contained 298 eligible links and 152 replies across Singapore, Japan, South Korea, Thailand and Indonesia. All eight frozen Phase 2 fingerprints and all three input digests matched. No collection or paid API calls were made.

The model was the same local Ollama Qwen 3.5 9B Q4_K_M (`56671c2ab938`), with seed 31, temperature 0 and a 4,096-token context. No changes to the task instructions, examples, retrieval formula, source checks or scoring rubric. New questions can change what gets retrieved, so there are two comparisons.

1. Rerun planning, retrieval, writing and verification from the same data.
2. Give the verifier exactly the previous drafts, snippets, distractors and source order. This isolates changes in its decisions from changes in what it sees.

**Native thinking.** Ollama reported thinking output for both the planner and the previously defined bicycle-repair control. Each exhausted a 2,700-token total generation allowance before returning valid JSON. The planner took 878.96 seconds and the control took 1,586.37 seconds including queueing. Neither has an accuracy score. This is a completion limit under these settings. Unrestricted generation was not evaluated.

**Budgeted thinking.** I allowed up to 256 thinking tokens per model step using Ollama's `think=true`. When the response reached the limit, Pulse continued from the same Qwen conversation in memory with the thinking block closed, using raw completion with thinking off, the existing JSON schema and the original final-answer allowance. This tests a bounded continuation strategy. The early cutoff can interrupt a useful line of reasoning. Only counters and final answers are stored. The original non-thinking cache stays separate.

## Fixed-draft verification

The old verifier and the budgeted one each assigned the original source **and** supplied an exact span on 1 of 6 claims. A span match only measures traceability. A statement can still overreach the passage. Neither accepted a comparison.

| Topic | Original source labels in order | Thinking off | Budgeted thinking | Seconds with budget |
| --- | --- | --- | --- | ---: |
| Running clubs | B, B | B, A | Neither, neither | 365.21 |
| Blind boxes | A, B | A, B | A, B | 212.40 |
| Coworking spaces | B, A | A, B | A, B | 176.86 |

“Original” means the passage cited by the generator. It is not a gold truth label. In running, the new verifier rightly withheld support for an invented app requirement but also lost the directory attribution. Only the Japanese product listing passed the combined source and span check in both modes. Both judges called all three questions unrelated.

**Positive control.** In the existing synthetic example, one shop lends a bicycle during repairs and another mechanic repairs it at home. Both facts appear word-for-word. Both verifiers chose both correct passages and exact spans, then incorrectly called the comparison unrelated. The original took 88.06 seconds and the budgeted retry took 396.75 seconds. This isolates a failure in the final comparison decision even when attribution succeeds.


## What the drafts actually said

These are summaries of experimental drafts. They describe individual examples. A reply on a Singapore-linked thread does not establish the respondent's location or how commonly a behaviour occurs. Scores use the [previous rubric](reasoning-evaluation.md) with one reviewer who knew the conditions. D, N and R mean depth, novelty and relevance on 0–2 scales. I audited supporting text independently of the automatic verdict.

| Topic | Previous focused draft | With budgeted thinking | D/N/R before → after |
| --- | --- | --- | --- |
| Running | Compared a schedule directory and an invented app requirement. | “How do running clubs accommodate different fitness levels?” A [Singapore reply](https://www.reddit.com/r/singaporefitness/comments/1phf8rq) recalls a 7:30 min/km pace group for 5 km runs. A [Jakarta club](https://dkrc.club/jakarta) describes coached training for all levels. | 1/1/2 → 2/1/2 |
| Blind boxes | Compared the number of designs with a different item's price. | “Can you choose specific blind box figures before purchase?” A [shopper](https://www.tiktok.com/@manganimist/video/7718931102383082783) describes feeling packs to recognise figures. The [Tokyo announcement](https://prtimes.jp/main/html/rd/p/000000184.000091783.html) only describes a temporary store. | 0/0/1 → 0/1/1 |
| Coworking | Asked about balancing focus with social contact but misread rules about calls. | “Which coworking space offers 24-hour access versus hourly passes?” A [Tokyo operator](https://www.instagram.com/reel/CWKBLkiBEzU) advertises continuous opening. A [Singapore poster](https://www.reddit.com/r/asksingapore/comments/1km8zqq) asks for pass recommendations. | 2/1/2 → 0/0/1 |

- **Running** yielded the most comparable pair. The Singapore paraphrase dropped the writer's uncertainty. Qwen copied a truncated Indonesian passage for Jakarta instead of producing the requested English answer. The English summary above is my reading. Nothing shows that one approach excludes the other.
- **Blind boxes** surfaced an interesting workaround on one side. Both fragments are traceable, but store duration cannot tell us whether a buyer can identify a figure in advance. A first-person comment also came through as the model's own wording.
- **Coworking** combined hours of operation and billing intervals. A request for passes is not evidence of an offer. The Japanese listing supports the hours, but Qwen rendered the venue as “Shibuya Matoh” when the source identifies Shibuya Shoto.

On a strict reading, **three of six** new draft entries are fully supported factual statements, matching the previous three of six. These comprise the Jakarta excerpt and both blind-box fragments. The remaining entries consist of a lost qualifier, a name error and a request instead of a factual answer. Credit for the fragments concerns source fidelity only. Each pair used two distinct links, one per side. No pair had independent corroboration on both sides. No change in national behaviour can be inferred.


## Verdicts, timing and replay

On the newly generated drafts, the budgeted verifier identified the intended first source and a verbatim span for each topic. For the second source it chose the wrong passage for Jakarta, withheld support for the Tokyo pop-up and withheld support for the Singapore request. All three questions were labelled unrelated. The combined source and span count on changed drafts rose from one to three. This compares different claims, and matching the first source did not catch the missing qualifier or the incorrect venue name. There was no gain on the fixed inputs.

The shared plan took 1,166.13 seconds including waits. Subsequent stages took 608.84 seconds for running, 275.60 for blind boxes and 1,434.48 for coworking. The [run log](thinking-runs.json) separates wall time, generated tokens and decoding time. All 11 completed budgeted model steps, including the fixed-draft tests and control, reported thinking output and used all 256 thinking tokens before continuation. The task prompts and schemas for the plan, control and fixed-draft rechecks were checked against the originals. Replaying both batch commands with model requests blocked reproduced the recorded decisions and evidence, excluding timings.

Use the existing private Monid cache, local embeddings and Ollama model. These commands write separate experimental outputs under `.worldview/reasoning/2026-12-22/focused-thinking-256/`. The second requires the previous non-thinking focused run. Omitting `--thinking-budget 256` while retaining `--think` runs the native 2,700-token test. Omitting both flags runs the original comparison.

```sh
.venv-collector/bin/python -m collector.reasoning running blindboxes coworking --batch 2026-12-22 --variant focused --think --thinking-budget 256
.venv-collector/bin/python -m collector.reasoning running blindboxes coworking --batch 2026-12-22 --variant focused --think --thinking-budget 256 --recheck
```

This was a single deterministic run on three known topics. It does not establish how a larger thinking budget or fresh topics would perform. For the next test I would split source attribution from the shared-question verdict and evaluate each on known examples. The verifier already fails a positive control with perfect quotations. That makes its zero acceptance rate hard to interpret on its own.
