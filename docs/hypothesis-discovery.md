# Pulse · Discovery from a single observation

23 December 2026 · [Ranked observations](hypothesis-digest.md) · [Machine results](hypothesis-results.json) · [Prior run](insight-quality.md)

**A better source of leads, with no gain in corroboration.** Starting from individual accounts surfaced 14 observations, six rated standout. Applying the same single-account standard to evidence from the older pipeline surfaced eight, one rated standout. None of the 28 hypotheses tested in the new run found a second directly supporting thread.

## Comparison on the December 22 sample

Same 378 threads and 289 replies across five markets. The old pipeline and data were checked against the [earlier manifest](../config/coverage/quality.sha256). The new discovery prompts, scoring rules and code were [frozen separately](../config/coverage/hypotheses.sha256) before inference. These are development topics used in earlier tests. Luna performed discovery, verification and scoring. Its interest scores are subjective and share model biases.

| Treatment | Standout | Useful | Ordinary | Total | Market–topic pairs represented |
|---|---:|---:|---:|---:|---:|
| Older pipeline, individual facts rescored | 1 | 4 | 3 | 8 | 5 |
| New discovery, individual observations | 6 | 8 | 0 | 14 | 12 |
| Separate recovery pass, additions | 0 | 1 | 1 | 2 | 2 |
| Combined after removing duplicates | 6 | 12 | 4 | 22 | 13 |

The old production rule in this benchmark shortlisted zero. Its only evidence-stage pass, an Indonesian blind-box reaction, was disputed by the original editorial check. Under the new scoring it rated ordinary at 0/8. The retrospective single-account comparison takes the first direct fact per distinct URL from the prior source checks, including retries, and runs the same single-passage verification and scoring as the new approach. It cannot recover accounts that never entered those checks. This comparison measures the output of the two workflows. Their search budgets and prompts differ.

| Topic | Starting observations | Passed individual checks | Hypotheses tested | Two-thread matches |
|---|---:|---:|---:|---:|
| Blind boxes | 7 | 6 | 12 | 0 |
| Pet boarding | 5 | 3 | 6 | 0 |
| Secondhand furniture | 5 | 3 | 6 | 0 |
| Wedding dress rental | 7 | 2 | 4 | 0 |

## Why these leads are different

- **Blind boxes.** The previous result summarised a positive reaction. A new [Singapore-linked comment](https://www.tiktok.com/@manganimist/video/7718931102383082783) describes buying packs whose contents can be identified by touch. A different [Tokyo question](https://www.reddit.com/r/japantraveltips/comments/1rihma7) from the old pipeline asks where to buy already opened boxes. Together they suggest a question about how buyers reduce randomness. The examples come from different markets and describe different actions. They do not establish a recurring strategy in either market.
- **Wedding dress rental.** The old run had no surviving pair. In a [Japan discussion](https://www.reddit.com/r/japanlife/comments/1afa6px), a tall shopper expected trouble finding a suitable local dress and bought secondhand online. A useful lead about alternatives to rental, with no proof of actual local inventory shortages.
- **Secondhand furniture.** A [Korean desk account](https://interiorcostlab.tistory.com/101) describes filling a scratch with crayon. Nearby advice about odour removal was incorrectly attributed to the same buyer. The main check dropped the entire claim. A separate one-time attempt to remove unsupported clauses recovered the repair detail.
- **Pet boarding.** The same [Singapore report](https://www.reddit.com/r/singapore/comments/1612k4m) scored highly under both single-account approaches. Its severity contributes to salience. It remains an unverified report and cannot establish causation or prevalence.

## How the pipeline works

1. In each market and topic, Luna can choose up to two observations from different threads. Each is tied to one original passage and speaker role. No prior review labels are supplied.
2. Luna proposes a primary interpretation, a competing or less restrictive one and an opposing search. Local multilingual MiniLM retrieves related passages from other threads in the same market and topic.
3. The original seed must pass the existing direct-evidence check, including speaker role and a verbatim span. A separate editorial call sees the passage and the proposed fact. If it disputes the fact, the observation goes to review. Ordinary supported observations remain visible.
4. For each hypothesis, Luna checks the original passage, up to three nearby sources and up to two additional possible challenges. Two direct reports would still need the existing full-context pair check. When that succeeds, the earlier editorial rubric and the new interest ranking are both applied. Multiple hits on one thread never establish recurrence.
5. **Interest** is the sum of novelty, specificity, behavioural depth and explanatory value, each scored from 0 to 2. Ordinary is 0–2. Standout needs at least 6, nonzero novelty and full specificity. Remaining supported items are useful. **Evidence** is displayed separately as one account or two threads. Distinct threads do not prove independent authorship. The generated report keeps the highest-ranked item per source set, role and market–topic pair.

### Failure modes

Only 15 of the 28 tested interpretations were directly supported by their own starting passage. None had an additional direct match. Four opposing verdicts were recorded across the tests, which can reuse passages. The search therefore generated questions and exposed unsupported explanations. It did not establish them. Even high scores can reflect drama or a tangential detail. The shoe-fit complaint in a wedding dress discussion is an example.

The follow-up experiment attempted eight narrower claims where partial support and speaker role agreed. Two passed. The existing search pools were reused and all four additional hypothesis tests failed to establish recurrence. The headline 14 excludes those two additions. Do not use this score to infer national preferences.

**Recommendation.** Show a ranked observation feed with the source count always visible. Reserve a separate view for repeated patterns. The next experiment should check whether a proposed interpretation is already supported by its seed before searching for it, then retrieve other responses to the same problem, including different solutions.

## Cost and replay

The old main run used 147 calls, approximately US$0.02066 and 214.3 summed API seconds. The new main run used 218 calls, approximately US$0.02097 and 285.0 summed API seconds. Including rescoring controls and the recovery branch, total new estimated spend was US$0.02485. The original run was replayed from cache. No posts were recollected. Estimates use the existing Pulse Luna rate calculation. API time excludes local retrieval and differs from elapsed time.

With the private sample, earlier quality outputs, response caches and local multilingual MiniLM weights installed, run from the repository root.

```sh
set -e
for topic in blindboxes boarding furniture bridal; do
  .venv-collector/bin/python -m collector.hypothesis_discovery "$topic"
  .venv-collector/bin/python -m collector.hypothesis_control "$topic"
  .venv-collector/bin/python -m collector.hypothesis_recovery "$topic"
done
.venv-collector/bin/python -m collector.hypothesis_report
.venv-collector/bin/python -m pytest -q tests/python
```

The three inference commands are offline by default. Explicit `--live` allows Luna cache misses. They share the US$0.02 estimated cap per topic. The report writes `.worldview/behaviours/hypotheses/comparison.json` and prints the primary ranking. Private excerpts stay in the ignored cache. The existing website and research refresh are unchanged.
