# Bounded ReAct discovery on six topics

**The loop increased coverage from 15 to 19 exploratory leads. It did not produce a more surprising or better corroborated finding.** Two additions use source pairs previously rejected for weak connections. The other two introduce combinations that had not reached final review. I would keep this optional and use two rounds at most for exploratory work on similar data.

[Milestone 3 baseline](market-comparison.md) · [All 19 source-linked comparisons, scores and round counts](market-react-results.json) · [Discovery code](../collector/market_react.py)

## Same sample, same verifier

Pulse reused the existing 685 threads, 437 replies and 54 validated starting observations across Singapore, Japan, South Korea, Thailand and Indonesia. The saved baseline and the new run agree on all six input fingerprints. The baseline keeps its original 15 leads. The new loop excludes those source URL pairs and looks for additional ones. This measures the incremental benefit of more search on familiar topics. It cannot isolate the effect of feedback from the additional search budget.

| Topic | Baseline | Added | Combined | Added discovery cost, USD |
|---|---:|---:|---:|---:|
| Coworking | 5 | 0 | 5 | 0.00258 |
| Running clubs | 3 | 0 | 3 | 0.00357 |
| Blind boxes | 0 | 2 | 2 | 0.00365 |
| Pet boarding | 0 | 0 | 0 | 0.00319 |
| Secondhand furniture | 5 | 0 | 5 | 0.00325 |
| Wedding dress rental | 2 | 2 | 4 | 0.00298 |
| **Total** | **15** | **4** | **19** | **0.01922** |

In each round Luna can request up to three semantic searches or inspect replies to a previous result. It sees previous results, accepted questions and verifier feedback. Local multilingual MiniLM searches across the other markets. Luna can propose up to three comparisons per topic per round. The code enforces the returned IDs, distinct markets and distinct source URLs. Existing Luna checks require literal spans, supported roles and practical fit. Pulse searches for additional evidence of both claims in both markets and verifies potential matches. The loop stops on abstention, repeated actions alone or after three rounds. All model calls use the existing Luna client with reasoning effort set to none. The application drives the loop.

| Round | Search actions | Proposals | Added | Cumulative leads |
|---|---:|---:|---:|---:|
| 1 | 18 | 14 | 2 | 17 |
| 2 | 18 | 12 | 2 | 19 |
| 3 | 18 | 10 | 0 | 19 |

Of 36 proposals, 14 had weak links, six had invalid speaker roles, four were unsupported, four were unrelated, three used IDs outside the requested search and one failed the quote check. Four passed. Luna never chose the thread inspection tool. A separate branch reused round one and automatically showed other speakers in the rejected thread pairs where a validated anchor was available. Five inspections returned 67 passage slots. The sole proposed match failed support. This branch added zero leads.

## Did the findings get more interesting?

Luna scored the 19 comparisons one at a time, with the method, rank, previous scores and market labels omitted. The original passages can still reveal location. The rubric awards 0–2 each for novelty, specificity, depth and explanatory value. A standout requires at least 6/8 with nonzero novelty and full specificity. A disputed claim goes to review regardless of score. Luna also generated the comparisons, so this check shares its biases.

| Measure | Baseline | Four additions | Combined |
|---|---:|---:|---:|
| Useful | 11 | 4 | 15 |
| Ordinary | 1 | 0 | 1 |
| Needs review | 3 | 0 | 3 |
| Standout | 0 | 0 | 0 |
| Highest score | 5/8 | 5/8 | 5/8 |
| Different responses per verifier | 2 | 3 | 5 |
| Additional support on both sides | 0 | 0 | 0 |

All four additions scored 1/2 on novelty. The following source audit is my assessment of the cached excerpts. Market labels refer to source collections. None establishes a population difference.

### Wedding dress rental

The [baseline](market-comparison.md) paired a tall shopper finding a secondhand dress online with a buyer getting a custom dress tailored.

- **Fitting restrictions, 5/8.** A [Thai commenter](https://www.youtube.com/watch?v=6-WOTL1ADXE) says only some dresses may be available to try. A [Singapore question](https://www.reddit.com/r/asksingapore/comments/1lmjd64) asks about free fittings. The following text describes a fitting fee credited toward purchase or rental and a package with broader try-on access. Luna merged these voices. The research question worth keeping is whether the cost of exploring a range of dresses matters before a shopper chooses a gown. This pair previously failed practical fit review.
- **Buying elsewhere, 4/8.** A [Japan discussion](https://www.reddit.com/r/japanresidents/comments/1rw7tdy) describes a spouse buying a dress in the UK after disliking local options and getting the kimono locally. A [Korea discussion](https://www.reddit.com/r/korea/comments/fjyjn9) reports buying online and tailoring. Only the first mentions dissatisfaction. The second source also appeared in the baseline. The original fit comparison is more informative.

### Blind boxes

The baseline retained zero leads. Round two added two.

- **Judging a deal, 5/8.** A [Singapore audio-box buyer](https://www.reddit.com/r/singapore/comments/1v6w866) judged the contents against the advertised value. An [Osaka figure buyer](https://www.reddit.com/r/akira/comments/1vw434e) said the boxes were about half price and bought the remaining stock. A useful hypothesis is that shoppers judge value differently before opening versus after seeing the contents. Product category and timing could explain the entire contrast. This pair previously failed practical fit review.
- **Finding stock, 5/8.** A [Tokyo reply](https://www.reddit.com/r/mofusand/comments/1tu9u5w) reports store availability. A [Seoul thread](https://www.reddit.com/r/seoul/comments/1mkivuc) mentions stores, vending machines and ordering online. The excerpt appears to combine speakers. This is mainly shopping advice.

The most interesting rejected pairing connected [choosing packs by feel](https://www.tiktok.com/@manganimist/video/7718931102383082783) with [asking about opened boxes](https://www.reddit.com/r/japantraveltips/comments/1rihma7). ReAct found this in round one. Final review rejected the speaker role. The question about obtaining a specific character is worth revisiting after separating titles from replies.

## Recommendation and cost

Prioritise speaker separation and a check that the common question makes no unsupported assumptions about either side. Preserve prior rejection reasons when a pair returns. Run a fresh-topic test before changing default behaviour. On these six topics the third round bought no further coverage.

| Experiment | New Luna calls | Estimated USD | Summed API seconds |
|---|---:|---:|---:|
| ReAct discovery | 97 | 0.019223 | 176.2 |
| Blind assessment of both sets | 19 | 0.001971 | 30.3 |
| Forced inspection branch | 5 | 0.000749 | 9.0 |
| **Total** | **121** | **0.021943** | **215.5** |

The previous run cost approximately $0.05579 and was reused. No new Monid calls were made. Costs use Pulse's existing Luna estimate. Parallel topic processing means summed API time differs from elapsed time. Local embedding time is excluded.

## Replay

With the private Milestone 3 artifacts, Luna response caches and local MiniLM weights present, run from the repository root.

```sh
.venv-collector/bin/python -m collector.market_react
.venv-collector/bin/python -m collector.market_react_eval
.venv-collector/bin/python -m collector.market_react_probe
.venv-collector/bin/python -m pytest -q tests/python
```

Each command defaults to cached inference. Use `--live` on a discovery or assessment command only to permit billable misses. All three share a cumulative $0.02 ceiling per topic. Private traces and the combined report live in `.worldview/behaviours/markets/react/`. The [protocol checksums](../config/coverage/market-react.sha256) identify the replay version. The public snapshot excludes raw passages and verification quotes.
