# Milestone 1 · Evidence coverage across six topics

22 December 2026 · [All 30 topic–country pairs](coverage-markets.csv) · [42 new source links](coverage-evidence.csv) · [Full counts and usage](coverage-results.json)

**Start with first-hand experience searches.** Adding multilingual web searches and a targeted social pass raised the count of useful threads found by the same screening and review process from **61 to 93** (+32, 52%). Coverage increased from **5 to 16 of 30 pairs**. Reviewing all 232 additions identified another 10 useful threads missed by the model. These 10 are excluded from the matched comparison.

## Audit before expansion

The original six saved reports yielded 456 links and 367 replies. Removing three near-duplicate parent texts and 41 duplicate, empty or echoed replies left 453 threads and 326 replies. Six topic–country pairs had no retained replies. The model classified 162 parent excerpts as editorial, 94 as listings, 85 as promotions, 110 as discussions and two as other. An informative reply could still qualify a thread with a generic parent.

Of 61 baseline threads that passed both checks, **51 were from Reddit**. Only one came from the general web category. That concentration matters when comparing markets where different platforms dominate the sample.

The unit is one distinct URL with its available excerpt and replies. A thread is useful if it contains a concrete consumer action, actual difficulty or actionable workaround related to the topic. Generic opinions, questions alone, listings, promotions and summaries do not qualify. Twenty comments in a thread still count as one source. A pair clears the provisional coverage threshold with at least three confirmed threads across at least two channels (web, Reddit, Instagram, TikTok or YouTube). This is a minimum for investigation. It establishes neither independent authorship nor recurring behaviour.

## What each pass added

| Cumulative sample | Threads | Replies | Luna flagged | Confirmed after review | Pairs meeting threshold |
|---|---:|---:|---:|---:|---:|
| Baseline | 453 | 326 | 74 | 61 | 5 |
| With open web searches | 674 | 350 | 114 | 87 | 14 |
| With targeted social searches | 685 | 437 | 120 | 93 | 16 |

| Topic | Baseline confirmed | Web added | Social added | Combined confirmed | All useful additions including misses | Markets meeting threshold after both passes |
|---|---:|---:|---:|---:|---:|---|
| Running clubs | 6 | 5 | 2 | 13 | 11 | SG, KR, TH |
| Blind boxes | 18 | 3 | 1 | 22 | 4 | SG, JP, TH, ID |
| Coworking spaces | 17 | 9 | 2 | 28 | 14 | SG, JP, KR, ID |
| Pet boarding | 4 | 4 | 0 | 8 | 5 | SG |
| Secondhand furniture | 8 | 2 | 1 | 11 | 4 | KR, ID |
| Wedding dress rental | 8 | 3 | 0 | 11 | 4 | JP, KR |

| Market | Baseline confirmed | Combined confirmed | All useful additions including misses |
|---|---:|---:|---:|
| Singapore | 11 | 23 | 18 |
| Japan | 14 | 18 | 4 |
| South Korea | 16 | 24 | 10 |
| Thailand | 13 | 15 | 4 |
| Indonesia | 7 | 13 | 6 |

### Open web

The [fixed templates](../config/coverage/expansion.json) reused the existing local topic terms and market place names. They added three kinds of query in English, Japanese, Korean, Thai and Indonesian. Examples include 体験談, 내돈내산 후기, ประสบการณ์จริง and review jujur. The same templates applied across all six topics. The baseline already contained localized terms. This measures the incremental yield of extra searches with local intent phrases. An equal-budget control would be needed to isolate the effect of phrasing from extra search volume.

90 free Monid searches returned 892 hits. The existing topic and geography checks retained 267 appearances and 244 distinct candidates. Removing 22 existing URLs and one near copy left 221 new threads. Four comment lookups yielded 24 retained replies. Reviewing every addition found **35 useful threads out of 221 (15.8%)**. The model classified 142 of 221 parents as editorial.

| Query intent | Searches | New threads matched | Useful after full review | Useful unique to this intent |
|---|---:|---:|---:|---:|
| Personal experience | 30 | 82 | 27 | 23 |
| Problems and regrets | 30 | 68 | 8 | 6 |
| Workarounds and tips | 30 | 91 | 4 | 2 |

Queries overlap. Four useful threads matched two intents. Experience searches alone recovered 27 of 35 useful additions from the broad pass at one third of its search volume.

### Targeted social follow-up

Only seven of the 221 additions came from the four supported social channels. A [second pass](../config/coverage/social.json) repeated the 30 experience queries restricted to these domains. Of 253 hits, 22 qualified and 11 were new. Ten comment lookups returned 87 retained replies, **78% of the 111 new replies**. Four pairs still lacked replies after both passes.

This follow-up added **7 useful threads out of 11 (64%)**. It produced fewer useful threads per search than the broad pass (7/30 versus 35/90). The follow-up ran second and could only claim net additions. Its small sample makes the high yield per link uncertain. Use it for missing perspectives and reply depth.

## What the additions reveal

These examples paraphrase saved snippets and replies. Full pages and author identities were not independently verified.

- Earlier Tokyo and Bali threads often discussed [which workspace to use](https://www.reddit.com/r/tokyo/comments/1n8vcuw) or [opening hours and chairs](https://www.reddit.com/r/bali/comments/1friayd). A new [Tokyo review](https://koesiru.jp/ranking/56) described a business traveller whose employer had no spare desk at headquarters. A [Jakarta provider-hosted testimonial](https://space.creya.co.id/coworking-space/jakarta-barat) mentioned working elsewhere during home renovations. Both suggest temporary loss of a normal workspace as a reason to try coworking. Look for independent examples in each market before inferring a difference.
- A [Singapore runner](https://www.reddit.com/r/asksingapore/comments/1x3apk1) described waiting 45 minutes to start, long enough to finish a solo run. A [Seoul participant](https://kimsgotmoney.com/101) recommended arriving dressed because the session had no changing room. These give Pulse specific pre-run obstacles to investigate.
- Three of the four confirmed Singapore pet boarding threads came from PetBacker. Even where the channel threshold passes, one provider can shape the apparent pattern.

## Checks and limits

1. The audit preceded collection. The original reports and regular refresh workflow remain unchanged. The existing geographic filter requires a place reference or local community and drops ambiguous matches. Of the 42 useful additions, 34 have place mentions and eight have local community evidence. Neither proves residence. Market search, platform and language bias remain.
2. Baseline URLs take precedence, followed by broad expansion then social expansion. The [deduplication and rubric](../collector/coverage_quality.py) normalize URLs, compare substantial parent text at 90% similarity within subject and remove normalized repeat replies. Each pass requested up to 20 replies from at most one new eligible social thread per pair. Search snippets and replies can be truncated. A distinct URL can still represent the same business or author.
3. A local Qwen attempt was interrupted due to slow inference under contention. No Qwen judgments were included. GPT-6 Luna screened all 1,122 passages under the same rubric. The input omitted search arm, explicit market tags, links and author fields. Common contact patterns were masked, and storage was disabled. Each reply was classified with parent context.
4. I reviewed 111 shuffled threads without displaying model votes or search arm, including 50 baseline, 50 broad and all 11 targeted threads. I then checked every model-positive thread and every new thread against saved excerpts. These are assistant judgments, with no independent human validation. The [sample](../config/coverage/review.json) and [review decisions](../config/coverage/screen.json) apply only to this snapshot. Rejections included grooming in a boarding search and pest control in a coworking search.
5. The matched comparison retains 61/74 baseline flags and 32/46 new flags. The full review found 9 more useful broad results and 1 more targeted result. The baseline sample also found 3 missed threads, leaving 341 baseline negatives unreviewed. **The 52% increase measures useful threads surfaced by the same process.** The true increase in all available useful evidence is unknown. In the JSON, use `screen` and `totalReview` for reviewed counts. Plain `useful` counts are model predictions.
6. Monid collection used its free endpoints for 120 searches and 14 comment lookups ($0). Luna used 37 requests, 123,136 input and 4,821 output tokens, with 73.84 seconds of recorded API time. Estimated cost was **US$0.01779** using [Luna pricing](https://developers.openai.com/api/docs/models/gpt-6-luna) and [prompt caching rates](https://developers.openai.com/api/docs/guides/prompt-caching). This is a usage estimate, independent of account credits.

## Replay

From the repository root with the original research and holdout caches, the private Monid responses and the saved Luna classifications available locally, run the following offline.

```sh
shasum -a 256 -c config/coverage/protocol.sha256
.venv-collector/bin/python -m collector.coverage audit
.venv-collector/bin/python -m collector.coverage collect
.venv-collector/bin/python -m collector.coverage social
.venv-collector/bin/python -m collector.coverage classify --luna
.venv-collector/bin/python -m collector.coverage report --luna
.venv-collector/bin/python -m collector.coverage_review
.venv-collector/bin/python -m pytest -q tests/python
```

The review exports `screened-markets.csv`, `new-evidence.csv` and `reviewed.json` under `.worldview/coverage/`. Private response caches and raw excerpts stay outside the published files. Without those caches, use the linked exports. Only explicit `--live` on collection or Luna classification permits remote calls. Live Luna classification can incur charges and uses a cumulative estimated $0.02 guard. Omitting `--luna` on classify and report uses local Ollama. The fixed review requires the original Luna predictions and evidence.

## Next decision

Pilot recurring behaviour extraction on coworking and running clubs. Require independent support for each behaviour, search for the same behaviour elsewhere and keep weak pairs marked as insufficient. Prioritize experience searches, add targeted social lookups where replies are scarce and reserve workaround queries for specific gaps. The pilot measures evidence availability. Whether those additions improve generated cross-country insights remains untested.
