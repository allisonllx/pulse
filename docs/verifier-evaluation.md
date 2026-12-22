# Independent evaluation of the Pulse verifier

**Keep the individual support check. Treat the other two judgments as advisory.** The three checks scored 20/20, 18/20 and 15/20 on separate tests. No original comparison passed. All three manual examples were also rejected despite every supporting claim passing. The split is useful for diagnosing errors. It has not established an improvement in the quality or number of published insights.

## Protocol

The [previous verifier](thinking-evaluation.md) judged source attribution, quotations and the comparison together. It rejected a known-good bicycle example even when it got both sources right. The new verifier checks the identity of each passage in code and asks Qwen one question per call. It never sees expected labels or earlier verdicts. Two separate source checks and both editorial checks must pass. Keeping all four decisions, including those after a veto, lets us diagnose where an example failed.

- **Support** asks whether one original-language excerpt entails one complete claim, including its qualifiers. The excerpt is bound to the original link and exact reply or post. It remains available privately. There is no model-generated quotation to retype or wrong distractor to select. This checks the claim against the supplied text. It cannot authenticate the underlying post.
- **Comparability** assumes both claims are true. Does each answer the same practical question as written?
- **Interestingness** assumes truth and comparability. Is there an unexpected constraint, workaround or trade-off? Treat this as an editorial preference. A blanket “yes” cannot distinguish genuinely interesting pairs.

### Inputs and scoring

The [benchmark](../config/verifier/benchmark.json) contains 60 labelled synthetic tests. Each stage gets 12 development cases and 8 held-out cases, with equal numbers of positive and negative examples. The split and labels were fixed before running inference. The file SHA-256 is `c43404d4c82c33c697b35884560439b361782d8476793ff22e3a99c63068b778`. Each held-out example uses a separate question or passage from that stage's development set. The bicycle example is a known positive control in development. A false positive means accepting a case labelled negative. A false negative means rejecting a case labelled positive.

The labels reflect one evaluation author's judgment. Some negatives are deliberately easy. The support set includes English, Japanese, Korean and Indonesian examples. The other tasks use English. This is a diagnostic sample. It cannot measure agreement among readers or establish real-world accuracy.

### Same-data replay

Use the December 22 offline cache for running clubs, blind boxes and coworking spaces. The original [focused experiment](reasoning-results.md) is the baseline. Its six non-thinking draft statements, cited excerpts and three questions are fixed. The [earlier review](reasoning-results.md) counted three fully supported statements, found that the shopping pair mixed different attributes and identified the coworking question as the most useful idea. The Singapore schedule listing is a boundary case. The saved text completes “meeting point” but the 240-character excerpt ends at “meeting p”. Report that distinction instead of silently expanding the verifier's context.

Keep the local Qwen 3.5 9B model, 4,096-token context, temperature zero, seed 31, thinking off, collection, planner, retrieval and drafting unchanged. No live Monid, paid inference or third-party requests. These three topics are known cases. The held-out tests are additional synthetic examples, not freshly collected country data.


## Results

| Check | Development | Held out | Combined | True positives | True negatives | False positives | False negatives |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Factual support | 12/12 | 8/8 | 20/20 | 10 | 10 | 0 | 0 |
| Same question | 11/12 | 7/8 | 18/20 | 8 | 10 | 0 | 2 |
| Interesting difference | 9/12 | 6/8 | 15/20 | 5 | 10 | 0 | 5 |

The prompts were unchanged throughout. The [case log](verifier-results.json) records predictions, reference labels, cache identifiers and timing. Scores count each unique case once. Some calls were prefetched or repeated while sharing the local model. The three stages used 36.0, 36.4 and 44.7 seconds of model decoding respectively across the recorded 20 cases per stage. They spent much longer waiting in the shared GPU queue. These are decoding times, not end-to-end latencies.

- **Support.** All ten positives and ten negatives passed their tests, including conditional prices, negation, uncertainty and requests. The sample is small and the passages are much cleaner than actual social posts.
- **Comparability.** The verifier rejected two valid comparisons. A daily fee and a temporary suspension both answer how late returns are handled (c6). Queuing at an entrance versus an exit answers where to wait (c19), however mundane the difference.
- **Interest.** It missed five of ten positives (i7, i10, i12, i13, i18). These included medical access without travel, ways to get a bicycle home after the last train and rehearsal access earned by maintaining instruments. It rejected all ten deliberately mundane examples. Its recall of useful differences is only 50%.
- **Bicycle control.** The old verifier found both passages but rejected the question as unrelated. The separate checks accepted both claims, the comparison and the practical distinction between a loan bike and a home repair. This control was already known from earlier work.

## Replay of automatically generated comparisons

The input hashes, initial plans, retrieved pools, selected evidence and complete drafts matched the non-thinking focused run for all three subjects. The new checks took 23.28 seconds of model decoding in total across 12 decisions. Independent calls overlapped in the queue. Twelve answers were replayed from cache through the full pipeline, with generation blocked, to check the integration.

| Topic | Claim 1 | Claim 2 | Same question | Interesting | Accepted |
| --- | --- | --- | --- | --- | --- |
| Running clubs | Yes | No | No | No | No |
| Blind boxes | Yes | Yes | No | No | No |
| Coworking spaces | Yes | No | No | No | No |

**Running clubs.** The verifier accepted the [Singapore schedule](https://runningcrews.com/run-clubs/singapore) despite the clipped final word. It rejected the unsupported assertion that [a Seoul club](https://runtalk.kr/crew/226088) requires an app to view the schedule. The old verifier reported an unverified span without isolating this distinction.

**Blind boxes.** A [Japanese listing](https://tokyointerior-onlineshop.com/view/item/000000024788) describes six designs and a secret figure. A [Singapore promotion](https://www.instagram.com/reel/DeqnqqDkWPK) specifies $12.90 per box. The new verifier accepted both details, then rejected them as answers to “Where can I buy a random toy collection today?” Neither establishes current availability. This is the clearest example of why the checks need separate outputs.

**Coworking.** The verifier rejected a claim that all free desks at a [Tokyo workspace](https://techgym.jp/tokyo/entre-salon-ginza) prohibit calls. There are separate zones. It accepted an inference about quieter spots for focus in a [Singapore reply](https://www.reddit.com/r/asksingapore/comments/1tlmzn5) whose ending is cut off. The previous strict review marked that detail unsupported. Under that rubric, the verifier agreed on five of the six claims with one false positive. Its perfect synthetic support score did not carry over. The question about balancing concentration and connection still has potential.

Overall, **0/3 comparisons passed in each pipeline**. The old source-and-span test and the new single-passage decision measure different things. Counting four positive votes as four newly verified facts would overstate the result.


## Stronger examples and deliberate citation errors

As a follow-up I adapted the [earlier manual spot checks](phase2.md) into [three explicit test pairs](../config/verifier/editorial.json) after the automated replay. These are diagnostic controls only. No examples were added to the generator, prompts or evidence search. I also checked all six automatic claims against the opposite side's passage.

| Editorial question | Evidence from the same data | Support | Comparable | Interesting |
| --- | --- | --- | --- | --- |
| Who organises the weekly group runs? | [Experienced runners at ASICS](https://www.asics.com/sg/en-sg/mk/runningclub) and [Seoul's city programme](https://sports.seoul.go.kr/main/board/10/8261/board_view.do) | Both | No | No |
| What does a collector have to pay to get a blind box? | A [minimum spend for a giveaway](https://www.instagram.com/reel/DeMDJxKpiyH) and a [resale listing with separate prices](https://www.reddit.com/r/girlsundpanzer/comments/1oqoq1p) | Both | No | No |
| What access can an occasional worker get? | [Private space from 15 minutes](https://comolu.jp/facility/tokyo/tokyonihonbashi) and a [24-hour space reportedly free after registration](https://www.reddit.com/r/bangkok/comments/1vcdjmb) | Both | No | No |

All six swapped citations were rejected. The editorial tests show why a zero publication rate is difficult to interpret. The running examples both address organisers. The other comparisons cross sales contexts and billing versus opening hours, so a strict reviewer might disagree about how closely they match. These are prompts for investigation. They are not gold-standard national contrasts.

## Recommendation

Keep the experiment separate from publication. Use support checks to flag statements for correction. Keep the underlying passage accessible during review, especially for clipped text. Preserve supported pairs for review even when interest is low. The experiment records all decisions privately, and publication still requires every check to pass.

The model missed half the interesting synthetic positives and rejected every real comparison. I would compare another model on **the same frozen cases** before replacing the rest of Pulse. Add harder, independently labelled real examples to a separate test set. Focus on false rejection of useful pairs and false acceptance of plausible but unsupported claims. There is no evidence here that any particular alternative would win.

## Replay

Use the collector environment with local Ollama and the installed Qwen 3.5 9B model (ID prefix `56671c2ab938`). The synthetic tests need no Monid data. The topic replay requires the existing reports, the private December cache and the local multilingual encoder.

```sh
.venv-collector/bin/python -m collector.verifier_benchmark development --workers 4
.venv-collector/bin/python -m collector.verifier_benchmark holdout --workers 4
.venv-collector/bin/python -m collector.reasoning running blindboxes coworking --batch 2026-12-22 --variant split
.venv-collector/bin/python -m collector.verifier_controls
.venv-collector/bin/python -m pytest tests/python -q
```

The new variant leaves the original default unchanged. Model requests go to loopback. Benchmark warm replays use cached results. The commands above write private logs, including the per-topic votes in `.worldview/reasoning/2026-12-22/split/`. Replaying the benchmarks, automatic drafts and controls with generation requests blocked reproduced all recorded results. No public findings were changed.
