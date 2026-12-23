# Does interpretation make Pulse more interesting?

**A small gain in research ideas, with no stronger evidence of country differences.** Luna preferred five new questions in both presentation orders. Two of those five also passed the full interpretation review. Neither earned the highest novelty grade. The dress-fitting example is the strongest. The other relies partly on a buying guide.

[Current speaker-separated comparisons](market-speakers.md) · [Generated hypotheses, tests, ratings and sources](interpretation-results.json) · [Interpretation code](../collector/market_interpret.py)

## Results on the same expanded sample

| Topic | Current comparisons | Matched | First-pass question wins | Full interpretations retained |
|---|---:|---:|---:|---:|
| Coworking | 8 | 8 | 2 | 0 |
| Running clubs | 2 | 2 | 1 | 0 |
| Blind boxes | 0 | 0 | — | — |
| Pet boarding | 1 | 1 | 0 | 0 |
| Secondhand furniture | 4 | 3 | 1 | 1 |
| Wedding dress rental | 4 | 3 | 1 | 1 |
| **Total** | **19** | **17** | **5** | **2** |

The two previously disputed comparisons stayed in review. Pulse kept the original facts and confidence labels on all 19. For a topic with no eligible comparison, a separate branch generated questions from pairs that reached source verification but failed the practical connection check. All five were blind-box pairs. These can share threads and none counts as a recovered fact, accepted comparison or matched win.

## What changed

The examples below paraphrase Luna's outputs. The JSON preserves the generated language, ratings and source positions.

### Wedding dresses · A fitting fee might change the shortlist

**Before.** Which conditions applied to fittings, and was the fee credited toward purchase?

**After.** Would shoppers try fewer dresses if each fitting had a fee, even if the shop credited it toward a later purchase?

A [Thai customer](https://www.youtube.com/watch?v=6-WOTL1ADXE) said only some dresses might be available to try. A [Tokyo shopper](https://www.reddit.com/r/tokyo/comments/1htt5ke) mentioned ¥1,000 per dress and a maximum of four per appointment. The comment cuts off during the discussion of how the charge is applied.

Luna proposed that paying to evaluate options could change how many dresses shoppers consider. A competing explanation is that the difference reflects individual shop policies with little effect on choices. Pulse suggested comparing a credited fitting fee with free fittings at the same seller and measuring dresses tried and purchases. Neither account reports how a change in price affected anyone's choice.

### Secondhand furniture · Could condition information replace a visit?

**Before.** Which signs of wear or damage do people look for?

**After.** Would better documentation of an item's condition reduce the need for an in-person inspection?

A [Singapore writer](https://undersgsun.com/2019/01/antiques-in-singapore-and-riders-cafe) described furniture needing substantial care. A [Korean guide](https://homesweethomejk.tistory.com/entry/vintage-interior-used-furniture-guide) recommended seeing and touching pieces. Pulse proposed showing otherwise comparable listings with varying levels of condition detail and checking whether people still choose to visit. Seeing the item in person may matter even when wear is well documented.

**Caveat.** The original pipeline labelled the Korean excerpt as experience. Its surrounding page is a guide. I would keep the test idea and withhold any claim about actual buyer behaviour in that market.

### Blind boxes · Research only

A [Singapore-linked shopper](https://www.tiktok.com/@manganimist/video/7718931102383082783) describes picking packs by feel. A [Tokyo question](https://www.reddit.com/r/japantraveltips/comments/1rihma7) asks where opened boxes can be bought. Luna's revised experiment kept prices and character information fixed and varied whether shoppers could feel the sealed packs. Would shoppers switch to opened boxes when touch is unavailable? That would help distinguish a preference for identifying the contents by touch from a preference for seeing exactly what one is buying.

This is the clearest example of what a separate hypothesis layer can preserve. The Tokyo question supplies no motive. The earlier speaker test had already surfaced the pair, so it is not an independent discovery.

### Why a better question was sometimes rejected

The strongest question-level novelty result compared [daytime setup advice](https://www.reddit.com/r/chiangmai/comments/1j2qzsi) with [a comment about office rental](https://www.reddit.com/r/seoul/comments/1lkg3ds) for overnight coworking access. The two accounts concern different providers. The proposed interpretation assumed a shared access rule. The full review rejected it.

A running-club question won both votes by pointing out that a fee question and a free meetup might be unrelated. Its proposed test did not resolve that uncertainty. The pet-boarding hypothesis was disputed. An additional account about a dog after boarding could not test a prediction about cat owners' choices.

## Method and safeguards

1. Freeze the original speaker-separated units and roles. Resolve each original source by URL, passage, market and, where available, exact segment offsets. Exclude the two original URLs from retrieval. Never give the generator the earlier follow-up or interest scores.
2. Generate two competing conditional explanations, an observable prediction per explanation, one distinguishing test, a limitation and a short follow-up question. The resulting ideas stay separate from observed facts.
3. Search the same expanded dataset of 685 threads and 437 replies with local multilingual MiniLM. Alternate between predictions and take up to six other discussion threads per comparison. Require a separate Luna assessment with literal supporting spans for both original claims. Reject weak bridges, indistinguishable alternatives and unsupported observations.
4. Compare the original and generated follow-ups with identical source material in two separate calls, reversing A/B order. Judge novelty, explanatory depth and practical value on 0–2 scales. A win requires a grounded question and consistent preference in both orders. The existing 8-point score describes observations and is not compared numerically to this scale.
5. Following the first failure analysis, independently check every proposed evidence match against the precise prediction and direction. A quote about the same subject is insufficient. Across the two runs, seven provisional hits out of 264 retrieval slots yielded zero confirmed matches. Slots can repeat across comparisons. There is no basis for upgrading any confidence label.
6. A final test on the better first pass compared the full interpretation with the existing comparison. Require a grounded idea, a test that distinguishes the predictions, positive novelty, depth and decision value, a preference for the interpretation, and a win in both question presentations. Only a 2 in every dimension earns the standout label. Otherwise retain the original when the checks disagree. This final quality check was introduced after the question trials.

## Experiments and cost

| Experiment | Consistent new question wins | Higher novelty both orders among wins | Grounding disputed | Order disagreement | Withheld |
|---|---:|---:|---:|---:|---:|
| Competing explanations | 5 | 4 | 8 | 3 | 1 |
| Revised decision prompts | 3 | 2 | 11 | 2 | 1 |

The first prompt asked for a revealing mechanism and an alternative. The revision required both to predict the same future choice and pushed the question toward a single hypothetical change. This produced some clearer tests but often introduced conditions the sources never established. Grounding disputes include disagreement in just one order. They are not all baseline wins.

| Stage | New requests | Estimated USD | Summed API seconds |
|---|---:|---:|---:|
| First generation and source checks | 44 | 0.008696 | 105.3 |
| First paired question evaluation | 34 | 0.003742 | 58.5 |
| Revision, paired evaluation and match checks for both runs | 85 | 0.013511 | 168.4 |
| Full interpretation ranking | 16 | 0.002099 | 29.4 |
| **Total** | **179** | **0.028047** | **361.5** |

No new collection. Costs use the existing Luna estimator. API seconds sum concurrent calls and exclude local embedding. The same model generated and assessed the ideas. Reversing order limits position bias but does not provide independent human judgment. These are familiar development topics and the full-card test only assessed the stronger first run.

**Recommendation.** Offer a separate optional research question with a proposed test. Keep the original comparison visible. Before making this the default, use independent readers and new topics to check whether the added questions change a real decision and explicitly distinguish guides from firsthand accounts.

## Replay

With the existing private expanded sample, speaker caches, local MiniLM weights and Luna response cache installed, run the following from the repository root.

```sh
.venv-collector/bin/python -m collector.market_interpret
.venv-collector/bin/python -m collector.market_interpret_eval
.venv-collector/bin/python -m collector.market_interpret_refine
.venv-collector/bin/python -m collector.market_interpret_rank
.venv-collector/bin/python -m collector.market_interpret_report
.venv-collector/bin/python -m pytest -q tests/python
```

The first four commands accept `--live` for billable cache misses and share an estimated $0.02 cumulative limit per topic. Without the flag all inference is cache-only. The final report is `.worldview/behaviours/markets/interpret/comparison.json`. The website, underlying observations and saved benchmarks remain unchanged.
