# Can targeted searches turn better ideas into verified findings?

**One additional useful hypothesis, zero new verified country differences.** Routing preserved both Luna successes and added a furniture question. A search for new evidence found a persuasive coworking example, but an account check showed the same person had written both comments.

[Six-topic results](selective-results.json) · [First-pass protocol](../config/coverage/selective.md) · [Earlier Sol comparison](sol-comparison.md) · [Runner](../collector/selective_benchmark.py)

## What changed

Pulse reused the expanded sample and the original 17 matched pairs. Five weak blind-box leads stayed separate. The routing decision uses the Luna results alone. A source-eligible comparison that lacks a retained hypothesis and a direct match can go to Sol. We allow one per topic, preferring a stable question win, then grounding, decision value, depth and novelty. The original Luna review, both presentation orders and retention rules still apply. An unsuccessful escalation keeps the previous result.

The earlier comparison had already generated and evaluated all drafts, so the runner reused five exact Sol requests and 22 Luna review calls. Routing here is a retrospective simulation on known topics. We did not measure generalisation or use the old Sol win labels to choose cases.

| Approach | Sol drafts | Useful hypotheses | Standout | Independent additional matches |
|---|---:|---:|---:|---:|
| Frozen Luna | 0 | 2 | 0 | 0 |
| Earlier all-Sol trial | 22 including 5 weak leads | 4 | 0 | 0 |
| Selective Sol | 5 | 3 | 0 | 0 |
| Selective Sol + scoped search | 5 reused | 3 | 0 | 0 |

The selective approach kept Luna’s wedding-dress question, missed Sol’s coworking and second furniture gains, and added Sol’s transport question. It saved about 77% of Sol generation cost against the complete 22-draft experiment. The earlier experiment included research-only drafts, so this is a comparison of the two actual workloads.

## All six topics

| Topic | Matched pairs | Useful, Luna → selective | First-pass comments | Extra comments | Outcome |
|---|---:|---:|---:|---:|---|
| Coworking | 8 | 0 → 0 | 19 | 0 | One apparent confirmation came from the same account |
| Running clubs | 2 | 0 → 0 | 0 | 1 | No useful match |
| Blind boxes | 0 | — | 20 | 20 | Two related accounts of duplicates in one thread, no controlled choice |
| Pet boarding | 1 | 0 → 0 | 0 | 10 | No explicit switch under the predicted conditions |
| Secondhand furniture | 3 | 1 → 2 | 6 | 0 | New hypothesis, no evidence separating cost from booking effort |
| Wedding dress rental | 3 | 1 → 1 | 15 | 0 | Rental liability mentioned, fitting-fee effect unknown |

Comments are screenable units, not independent people. A market label is a retrieval clue. A community or place mention does not establish where an author lives. The blind-box, running, coworking and boarding searches were exploratory. Only two of the three retained ideas received a search, given the one-per-topic limit.

## What the evidence shows

**Furniture.** Luna asked whether pickup availability affected where furniture was listed and who arranged transport. Sol asked “For furniture shoppers without a vehicle, does easier pickup booking or a lower hauling fee change where they buy?” That separates a booking feature from a price subsidy. The [Japan thread](https://www.reddit.com/r/japanlife/comments/1ilylp6) and [South Korea thread](https://www.reddit.com/r/living_in_korea/comments/mk9j2m) motivate the question. None of the six comments compared purchase channels while holding total cost or booking effort fixed.

**Coworking.** Sol proposed a distinction between staying late and getting back inside after leaving. The original review withheld that idea. The targeted search used the surviving Luna draft about late access. A [second Seoul thread](https://www.reddit.com/r/seoul/comments/1cl9k6o) described a 2022 inquiry about two providers. The commenter reported that someone might be able to stay late but struggle to re-enter. That detail makes the distinction worth investigating. The account matched the [original Seoul excerpt](https://www.reddit.com/r/seoul/comments/1lkg3ds). One person describing the same providers twice gives no independent confirmation, and the [Jakarta account](https://www.reddit.com/r/indonesia/comments/wn6xll) did not test re-entry.

**Blind boxes.** In a [collector discussion](https://www.reddit.com/r/sonnyangel/comments/1kvmzov), one person described duplicates and another indicated an intention to stop buying full boxes. Neither compared a sealed box with an opened box at the same price. The thread cannot establish a market difference or even a completed change in buying behaviour.

**Pet boarding.** The broader search surfaced a [Singapore discussion](https://www.reddit.com/r/asksingapore/comments/166hfv8) about sitters, trust and stressful stays. A sitter-only customer who distrusts boarding cannot establish that an owner changed their choice after a harmful boarding experience. This was a useful lead for a different question.

## Collection and verification

1. Luna drafts the phrases for the most promising uncorroborated idea in each topic. It sees the proposed idea, without raw comments or account identifiers. We corrected two language mismatches before sending searches by giving English its own field and keying rival phrases by language. The validator checks scripts and search syntax. It cannot guarantee translation quality.
2. The [search tool](../collector/hypothesis_collect.py) controls the topic, two source markets, domains and free endpoints. It sends an English decision query to Reddit via web search and a local-language counterexample query to social domains. Intent, platform and language therefore vary together. Differences in yield cannot be assigned to a single factor.
3. A thread must pass topic and location checks. The collector excludes prior threads, repeated URLs and ambiguous markets within a topic, selects at most one new thread per search and fetches up to 20 comments. It screens redacted comments separately and drops short or identical normalised text. Search snippets cannot verify a prediction.
4. [Luna screens](../collector/hypothesis_verify.py) batches of ten, proposing up to three anchored examples per batch. Another call checks the literal observation and speaker role. Direct candidates also face the original prediction test. A direct result needs a qualifying local thread and a distinct account relative to the original market evidence. The [account check](../collector/hypothesis_independence.py) currently supports identifiable Reddit comments only. Unresolved cases stay excluded. Distinct handles cannot prove distinct people.
5. The [initial protocol](../config/coverage/selective.md) covered 24 searches and ten new comment threads. After seeing empty markets we separately added one shorter English Reddit search per empty market, six in total. We also added the account check after investigating the apparent direct match. Both are post hoc changes. The draft predictions and acceptance gates for hypotheses stayed fixed.

| Pass | Search hits | Topic and place checks passed | Raw comments | Screened | Exact spans proposed | Direct candidates | Independent matches |
|---|---:|---:|---:|---:|---:|---:|---:|
| Initial | 215 | 42 | 72 | 60 | 5 | 2 | 0 |
| Broader fallback | 60 | 24 | 36 | 31 | 2 | 1 | 0 |

Three comments survived as context only. Of three proposed direct candidates, one failed the personal-observation check, one failed the prediction check and one failed account independence. The initial search covered six of twelve topic-market combinations with screenable comments. The fallback raised that to nine. Only coworking, furniture and blind boxes had screenable comments from both market searches. Even a pair of distinct opposing outcomes would trigger manual review, not a claim of prevalence.

## Cost and timing

- **Monid** charged $0 across 30 searches, 14 new-thread lookups and one original-thread account check. The existing client checks free pricing before calls and validates returned cost. Collection took 238.24 seconds initially and 102.48 seconds for the fallback, excluding the separate identity lookup.
- **New Luna calls** cost an estimated $0.003284 for 16 planning requests including six superseded requests and 20 verification requests. Recorded API durations sum to 104.9 seconds. Actual billing was not independently checked.
- **Cached calls** for five Sol drafts and their Luna reviews represented $0.021646 and $0.002999 respectively, with 42.6 and 40.5 summed API seconds. Repeating the final route from the frozen Luna baseline without these caches would be roughly $0.0275 including planning and checks at the observed usage. This excludes creating the original corpus and Luna baseline.

## Recommendation

Keep this path opt-in. The most useful change for reliability was detecting a repeated account. For discovery, separate predictions that can be checked in a public comment from questions requiring an experiment. A comment can establish that a person stayed late but could not get back in. A price-controlled estimate of how much easier booking changes purchases usually requires different data. Test that distinction on new topics before expanding collection.

## Reproduce

With the original private caches and Python environment, run the benchmark offline. The report omits raw comments, handles from comment lookups and verification quotes. Source links can contain public channel handles.

```sh
.venv-collector/bin/python -m collector.selective_benchmark
.venv-collector/bin/python -m pytest -q tests/python
```

The runner saves the comparison under `.worldview/behaviours/markets/interpret/selective/`. Use `--no-fallback` to inspect just the initial collection. Cost ledgers are cumulative for the experiment folder. The independent flags `--live-monid`, `--live-luna` and `--live-sol` permit cache misses for each service. The last two can incur charges. The runner is tied to the frozen six-topic sample. No website defaults changed.
