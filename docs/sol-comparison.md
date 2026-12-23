# Does a stronger interpretation model help Pulse?

**Keep Luna as the default.** Sol generated better experiments in several cases. Pulse retained four of Sol’s hypotheses and two of Luna’s. All the net gain came from secondhand furniture. Neither model found additional corroboration or established a country-level difference.

[Paired outputs, votes and source links](sol-results.json) · [Luna baseline](interpretation.md) · [Frozen inputs](../config/coverage/interpret-sol.sha256)

## What changed

We replaced GPT-6 Luna with GPT-6.2 Sol only for drafting the question, competing explanations, predictions, test and limitations. We reused Luna’s original first pass with the same prompt, schema and speaker-separated observations. All discovery before interpretation stayed fixed. Both drafts could drive different follow-up searches through the same multilingual MiniLM index of 1,807 speaker units from 685 threads and 437 replies across Singapore, Japan, South Korea, Thailand and Indonesia. Luna handled downstream evidence checks, challenges, ranking and comparative judging. There was no new collection.

Of the original 19 comparisons, two previously disputed pairs stayed out. Blind boxes had no eligible comparison. We ran five exploratory pairs separately to see what the models would propose when the link between observations was weak.

The [Sol configuration](../collector/interpret_sol.py) used low reasoning effort and a 1,520-token ceiling. The API rejected effort `none` for [Sol](https://developers.openai.com/api/docs/models/gpt-6.2-sol). Luna used `none`, temperature zero and a 620-token ceiling. Sol used the default sampling settings and reported zero reasoning tokens. This compares the two practical configurations. It cannot isolate the effect of model identity alone.

## Three ways to measure a win

1. **Full draft.** Luna saw both drafts without model names, once in each order. A winner needed both votes, a grounded interpretation and a test that could distinguish the explanations in both reviews, plus a passing source audit. Sol won 12 of 17, Luna won zero, three votes split by order and two pairs failed checks. Sol scored higher on novelty in both orders on eight pairs. Luna did so on zero.
2. **Question alone.** Showing only the proposed questions alongside the evidence reversed the preference. Luna won eight, Sol won three, three split by order, one tied and two had no acceptable winner. A preference for Sol’s complete explanations did not reliably carry over to the single sentence a reader might see.
3. **What Pulse would keep.** The existing pipeline compares each new question separately against the original follow-up from the speaker stage. Each model won five of 17 consistently. The full review also requires a grounded explanation, a concrete alternative and a discriminating test. Two Luna drafts and four Sol drafts survived. Neither earned the standout grade. The original factual observations and confidence labels stayed unchanged.

| Topic | Eligible pairs | Full draft wins, Luna / Sol | Question wins, Luna / Sol | Retained, Luna / Sol |
|---|---:|---:|---:|---:|
| Coworking | 8 | 0 / 5 | 3 / 1 | 0 / 1 |
| Running clubs | 2 | 0 / 2 | 2 / 0 | 0 / 0 |
| Pet boarding | 1 | 0 / 1 | 0 / 0 | 0 / 0 |
| Secondhand furniture | 3 | 0 / 3 | 0 / 2 | 1 / 3 |
| Wedding dress rental | 3 | 0 / 1 | 3 / 0 | 1 / 0 |
| **Total** | **17** | **0 / 12** | **8 / 3** | **2 / 4** |

In the separate blind-box set Sol won all five full comparisons. All five remained research only. We excluded them from the question comparison and retention totals.

The original question review flagged disputed grounding on 10 Sol drafts and eight Luna drafts. This flags uncertainty about assumptions, not a count of proven falsehoods. Four potential evidence matches for Sol failed the independent check. Neither arm confirmed any new match.

## What a reader would notice

### Furniture · Would buyers pay for convenience?

[Advice in Japan](https://www.reddit.com/r/japanlife/comments/1ilylp6) recommends peer sales if the buyer can collect. A [seller in South Korea](https://www.reddit.com/r/living_in_korea/comments/mk9j2m) describes a buyer hiring a truck driver to pick up a bed.

**Luna** — “Does pickup availability shape both where furniture is listed and who arranges its transport?”

**Sol** — “For furniture shoppers without a vehicle, does easier pickup booking or a lower hauling fee change where they buy?”

Sol proposed varying the fee and the ability to book a driver directly, independently, while tracking purchases of comparable items. That separates two decisions a marketplace could make, to integrate booking or subsidize hauling. Pulse retained Sol’s hypothesis. The question-only vote split. Neither source tells us which intervention would work.

### Coworking · Can you get in after hours?

[Chiang Mai advice](https://www.reddit.com/r/chiangmai/comments/1j2qzsi) mentions daytime setup and 24-hour spaces. A [Seoul comment](https://www.reddit.com/r/seoul/comments/1lkg3ds) says certain chains require an office rental. Both models asked similar questions. Sol made the alternative explicit. A building can be open all night while an individual plan still excludes overnight access. Its proposed check was to ask for activation during staffed hours on a non-office plan and verify authorized overnight entry. Pulse kept this as a question about particular sites. The historical terms remain unknown.

### Wedding dresses · When specificity overreaches

A [Thai shopper](https://www.youtube.com/watch?v=6-WOTL1ADXE) describes limited try-ons. A [Tokyo shopper](https://www.reddit.com/r/tokyo/comments/1htt5ke) mentions a fitting fee and a four-dress cap. The fee-credit discussion cuts off.

**Luna** — “When dress try-ons are limited or charged, how does that affect shoppers’ evaluation and purchase choices?”

**Sol, withheld** — “Does a tight fitting cap make shoppers try a backup before a favorite, even when fitting fees can count toward purchase?”

Neither speaker describes try-on order. Sol won the full draft comparison, yet only Luna’s question survived the existing review. This is why the head-to-head preference alone would be a poor release criterion.

### Blind boxes · A lead for future research

A [Singapore-linked video](https://www.tiktok.com/@manganimist/video/7718931102383082783) shows selection by touch. A [Tokyo question](https://www.reddit.com/r/japantraveltips/comments/1rihma7) seeks opened boxes. Luna asked whether these tactics serve the same purpose. Sol proposed comparing opened and sealed packs with the same known character at the same price. That could separate wanting certainty from valuing an intact seal. The sources establish neither motive, and the two posts failed the earlier comparison check.

## Cost and latency

Estimated using recorded token counts and the [API rates](https://developers.openai.com/api/docs/pricing/) used for this run. Times sum request durations and exclude local retrieval. They are not wall-clock times.

| Work | Requests | Estimated USD | API seconds |
|---|---:|---:|---:|
| Luna generation, reused from cache | 22 | 0.004081 | 65.2 |
| Sol generation | 22 | 0.096088 | 171.2 |
| Luna verification and ranking | 76 | 0.010701 | 121.6 |
| Luna full and question-only comparisons | 78 | 0.012272 | 143.3 |
| **New work only** | **176** | **0.119061** | **436.2** |

Sol generation cost about 23.5 times as much and took 2.6 times as long as Luna generation. The extra judging was for this evaluation. It need not run for every user request.

## Recommendation and limits

Keep Luna for everyday questions. Next, test selective Sol drafting when a supported observation leaves two actionable explanations open. Show the proposed test alongside the question. Evaluate that routing rule on fresh topics with blind human ratings before adopting it. This run did not test routing.

The sample is small, some pairs share threads, and these six topics have been used in prior experiments. Luna judged its own model family’s outputs. Reversing order helps detect position effects but cannot eliminate judge bias or establish factual accuracy. The counts measure research usefulness on this sample. They cannot establish how common a behaviour is in a market.

## Replay

From the repository root, with the original private evidence, local embedding model and response caches available, run the following commands. A clean checkout can inspect the [export](sol-results.json) without those caches.

```sh
shasum -a 256 -c config/coverage/interpret-sol.sha256
.venv-collector/bin/python -m collector.interpret_sol
.venv-collector/bin/python -m collector.interpret_compare
.venv-collector/bin/python -m collector.interpret_questions
.venv-collector/bin/python -m collector.interpret_comparison_report
cmp docs/sol-results.json .worldview/behaviours/markets/interpret/sol/comparison.json
```

The first three Python commands default to cache-only execution. Adding `--live` permits billable requests on misses. The three spending limits sum to US$0.25. The experiment is opt-in and leaves the website and default pipeline unchanged.
