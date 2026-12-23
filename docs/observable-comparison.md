# Does starting from observable behaviour improve Pulse?

**The new path found a useful running-club question. The previous path found a useful furniture question. Neither established a country difference.** Keep the observation layer and use both paths for research leads. This test gives no reason to replace the previous approach wholesale.

[Evidence and votes](observable-results.json) · [Earlier selective benchmark](selective-comparison.md) · [Initial protocol](../config/coverage/observable.md) · [Runner](../collector/observable_benchmark.py)

## What Pulse surfaced

### Running clubs · Does waiting feel costlier than travelling?

Two accounts in [one Singapore discussion](https://www.reddit.com/r/asksingapore/comments/1x3apk1) described different costs of attending. One person waited 45 minutes before the run began. Another found getting to the starting point too much effort.

Luna's first interpretation brought in social benefits that the evidence did not establish for both people. Sol narrowed the question.

> When two club runs begin equally long after leaving home, does it matter whether runners spend that time traveling or waiting?

An organiser could compare a nearby meetup with a scheduled wait against a more distant one that starts immediately, keeping time from home to the start equal. Track attendance. The original accounts do not show either person making that choice, and different locations could still confound the comparison.

This earned 1/2 for novelty, 2/2 for depth and 1/2 for decision value in both review orders. It is a hypothesis from two distinct accounts in one conversation. It cannot be counted as a recurring pattern or a country difference.

### Secondhand furniture · What the old approach kept

The previous pipeline linked [a question about buying and collecting furniture in Japan](https://www.reddit.com/r/japanlife/comments/1ilylp6) with [a seller’s account in South Korea](https://www.reddit.com/r/living_in_korea/comments/mk9j2m) of a buyer hiring a truck driver. Would easier booking or a cheaper pickup fee change where people buy?

That distinction could guide a marketplace choosing between integrated driver booking and delivery subsidies. It scored 1/2 for novelty, 2/2 for depth and 2/2 for decision value under the common review. The new path retained the sale as an observation but excluded the request as evidence of an action. This is a real loss of discovery coverage.

### Pet boarding · Why two independent accounts did not establish a pattern

In two Singapore threads [one owner reported distress after boarding](https://www.reddit.com/r/singapore/comments/1612k4m) and [another described a short adjustment period](https://www.reddit.com/r/asksingapore/comments/166hfv8). The reports do not establish a medical cause or describe comparable conditions. The general fact that both used boarding was too broad to count as a distinctive repeated behaviour. Sol's proposed test also conflated when inspection occurred with whether a booking was already committed. Pulse withheld the interpretation.

## Same evidence, different use

The input was 1,807 existing speaker units plus the same 91 screenable comments from the previous targeted searches. Pulse made zero live Monid calls. The old approach had used the extra comments primarily to test frozen hypotheses. The new one allowed them to seed observations. This is a pipeline comparison on the same corpus. The extra comments were originally collected for the prior hypotheses, so this is not a fresh holdout.

| Topic | Observations | Market linked | Account resolved | Local independent pairs | Old retained → common review | New retained |
|---|---:|---:|---:|---:|---:|---:|
| Coworking | 6 | 6 | 2 | 0 | 0 → 0 | 0 |
| Running clubs | 6 | 4 | 4 | 0 | 0 → 0 | 1 |
| Blind boxes | 4 | 2 | 1 | 0 | 0 → 0 | 0 |
| Pet boarding | 3 | 2 | 2 | 1 | 0 → 0 | 0 |
| Secondhand furniture | 4 | 3 | 2 | 0 | 2 → 1 | 0 |
| Wedding dress rental | 2 | 0 | 1 | 0 | 1 → 0 | 0 |
| **Total** | **25** | **17** | **12** | **1** | **3 → 1** | **1** |

The earlier pipeline retained three research ideas under its original rules. We rescored all three and the new drafts using the same Luna rubric without model labels, reversing source order and taking the weaker score. Both reviews must find the idea grounded and the test able to separate competing explanations. Novelty, depth and value must each reach at least one out of two. A standout needs two on all three. Neither system produced a standout. The new runner does not retroactively delete earlier results.

The old pipeline did not publish a comparable count of personal observations. The 25 observations cannot be interpreted as 25 extra discoveries. Neither the number of findings nor the model grades demonstrate higher overall quality. Luna also helped write and evaluate the ideas. Order reversal does not remove that bias.

## Three levels of evidence

1. **Verified observation.** Luna extracts a personal action or experienced outcome, anchors a continuous span in one redacted segment and checks speaker role, topic, literal support and location separately. Verification means the passage supports a self-report. There is no independent confirmation that the reported event occurred. Of 25 observations from 24 threads, 22 came from the original bank and three from the targeted follow-up. Location means an association with a place or local community. Eight observations had no defensible market label.
2. **Emerging pattern.** Pulse proposes specific recurring actions within markets and across the topic, then checks each member against its underlying passage. Evidence must come from distinct threads and distinct resolved accounts on the same platform, with copied text excluded. Twelve observations had identifiable accounts in the offline cache. Just one pair had the required independence and shared a market. Zero patterns passed. Sparse account coverage and concentrated threads sharply limit what this sample can establish.
3. **Interpretation.** Pulse first seeks comparisons across markets, then exploratory questions within a topic. It checks for the same decision and actor role, competing outcomes and possible exceptions among other observations. Different accounts in one thread can motivate a question. Such a question never earns recurrence by itself. Luna drafts first, then Sol can try up to three unresolved leads in the benchmark. Both leads needed Sol, one passed. No market-linked comparison survived. A potential market contrast would need local replication on both sides and review of opposing evidence before any claim.

## Iterations and trade-offs

The [initial protocol](../config/coverage/observable.md) preceded the first extraction. Subsequent checks were motivated by failures seen on these six topics. Results are exploratory.

| Step | Result | Limitation or reason for changing it |
|---|---|---|
| Extract and check anchors | 1,867 of 1,898 units screened, 114 proposals, 91 accepted initially | 31 unresolved or very short units excluded. Up to six proposals per batch of 20 can miss events. |
| Check speaker and geography | 72 candidate observations | Some statements still overstated what had happened. An upcoming fitting was presented as completed. |
| Audit each candidate alone | 39 passed | Strict wording checks dropped potentially informative details. Some explicit reports of duplicates were rejected. |
| Allow one narrower rewrite, then recheck | 17 recovered, 56 total before relevance screening | Shorter claims sometimes lost the decision, object or connection to the topic. |
| Require standalone information and remove overlaps | 28 informative, 25 retained | Removed two previews from threads with corresponding replies, including one translation, and a possible embedded testimonial. Preferring replies can also drop different speakers. |
| Group before interpreting | 0 patterns, 2 topic leads, 1 useful idea | A same-thread pair can suggest a question but never establish independent recurrence. |

For blind boxes, the old search found duplicate concerns. The stricter checks lost examples where the product or outcome was implied. For wedding dresses, geographically ambiguous comments from a global thread stayed unlocated. These exclusions illustrate the cost of insisting on direct support. A more useful next test would retrieve multiple independent local threads per observed action and keep requests in a separate research queue.

## Cost, timing and replay

| Stage including development iterations | API calls | Estimated USD | Summed API seconds |
|---|---:|---:|---:|
| Luna extraction and initial checks | 169 | 0.01711 | 173.8 |
| Luna audit and repair | 137 | 0.00999 | 152.8 |
| Luna grouping, comparisons and exception search | 75 | 0.00508 | 76.8 |
| Luna interpretation and judging, including old ideas | 16 | 0.00216 | 44.3 |
| Sol interpretation | 2 | 0.00902 | 24.1 |
| **Total** | **399** | **0.04335** | **471.7** |

These are usage estimates from the experiment's private ledgers, including superseded attempts. They exclude the frozen benchmark and data collection already paid for. Summed request duration differs from elapsed time because some requests ran concurrently.

From the repo root with the private caches present, replay offline.

```sh
.venv-collector/bin/python -m collector.observable_benchmark
.venv-collector/bin/python -m pytest -q tests/python
```

The runner checks the frozen bank fingerprints. It writes a private comparison under `.worldview/behaviours/markets/interpret/observable/`. Use `--export` to refresh the shareable JSON, which excludes raw passages, verification quotes and account IDs. Source URLs may contain public handles. The optional `--live-luna` and `--live-sol` flags permit billable model cache misses. This experiment does not change the website or default pipeline.
