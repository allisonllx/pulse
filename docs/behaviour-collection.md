# Can behaviour-driven search find recurring local patterns?

**More comparable evidence, no new automatic pattern.** Pulse went from 25 to 32 model-checked observations across six topics. The number of pairs that met the location, account and thread requirements rose from one to nine. No pair passed every check for a distinctive common behaviour. The previous running-club interpretation remains the only retained hypothesis.

[Baseline](observable-comparison.md) · [Frozen plan](../config/coverage/behaviour-collection.md) · [Results, source links and queries](behaviour-collection-results.json) · [Runner](../collector/behaviour_benchmark.py)

## Before and after

| Topic | Markets searched | New threads | Screened comments | Observations | Eligible local pairs |
|---|---|---:|---:|---:|---:|
| Coworking | Indonesia, Thailand | 6 | 57 | 6 → 9 | 0 → 3 |
| Running clubs | Singapore, Japan | 6 | 30 | 6 → 7 | 0 → 1 |
| Blind boxes | Singapore, Japan | 6 | 47 | 4 → 4 | 0 → 0 |
| Pet boarding | Singapore, Thailand | 5 | 44 | 3 → 5 | 1 → 4 |
| Secondhand furniture | Indonesia, Japan | 5 | 45 | 4 → 5 | 0 → 1 |
| Wedding dress rental | Japan, Thailand | 5 | 48 | 2 → 2 | 0 → 0 |
| **Total** | | **33** | **271** | **25 → 32** | **1 → 9** |

The original 25 observations were frozen. Only the additions were extracted again. A pair needs two different threads, distinct resolved accounts on the same platform, distinct text and the same market association. Pairs can share accounts with other pairs. A local discussion is not proof of residence. Market-linked observations rose from 17 to 24. Observations with an account match rose from 12 to 19.

**None of the seven additions was judged a direct repeat or opposite of its search seed.** The retrieval check used observation summaries. It can miss secondary details. The experiment measured the effect of adding evidence to the existing corpus. There was no equal-sized random or generic-search arm, so it cannot establish that these queries are more efficient than ordinary searches.

## What the sources actually say

### Pet boarding · A likely missed recurrence

A [Singapore owner in the original sample](https://www.reddit.com/r/asksingapore/comments/166hfv8) reported twice-daily updates during boarding. In a [new discussion](https://www.reddit.com/r/asksingapore/comments/1349472), another account reported daily WhatsApp updates at a different facility. These accounts support a narrow observation that two owners said they received regular updates. They do not establish that updates affected their booking decisions, reduced distress or distinguish Singapore from Thailand.

The new thread also contained a report of twice-daily updates from the **same account** as the older thread. Counting those two posts would have produced a spurious independent match. The old summary focused on adjustment time and omitted the updates. On the full passages, Luna proposed a shared behaviour but failed to verify it consistently across speakers. The regular-update example is a manual reading of the sources. It is excluded from the automated score.

### Coworking · Access is a different question from capacity

Pulse searched for seat shortages and availability. One [Chiang Mai participant](https://www.reddit.com/r/chiangmai/comments/1cds3ia) reported buying an eight-hour pass for 250 baht. Two [Jakarta commenters](https://www.reddit.com/r/jakarta/comments/1isbw93) described using different providers. None said a shortage drove the choice. Treating the new accounts as evidence of seat shortages would overstate them.

### Furniture · Broad similarity was too weak

One [Indonesian account](https://www.reddit.com/r/indonesia/comments/1dfk5i0) described buying a used manager's chair. [Another](https://www.reddit.com/r/indonesia/comments/1r6xrw8) described adapting secondhand foam for a vehicle and using leftover material for soundproofing. Their common ground was acquiring used furnishings. The second account offers an unusual reuse example, but the pair does not establish a shared workaround.

A [Japan thread](https://www.reddit.com/r/japanlife/comments/hva2wx) produced a seller-delivery observation on the initial pass. It did not survive the pooled rerun after more threads were added. The model's extraction and selection depend on batch composition. The table uses the final pooled output, not the union of favourable results.

## Method and experiments

1. **Frozen collection plan.** Choose the two markets with the highest historical Reddit reply volume per topic. Luna chooses one observed action or constraint. Each market gets one English Reddit query about it, one about an alternative and a locally phrased query across social domains. The domain allowlist, geographic checks, topic terms and caps live in code. The initial 36 web searches returned 338 hits, 98 passing the literal topic and place checks. Removing old and ambiguous threads and applying the caps yielded 23 threads. Of 190 comments, 161 were screenable and five survived observation review. Zero automatic patterns.
2. **Recover missed terms.** After seeing zero new pet-boarding threads, use Luna to recognise subtypes such as cat boarding among the same hits. Require an exact supporting span and keep location rules unchanged. Fill only unused slots, with no new searches. Ten additional threads brought the total to 33. Of 316 comments, 271 survived length and duplicate checks. Twenty proposals led to 15 initial passes, 13 batch-audit passes, nine strict passes and two narrower repairs. Seven passed the final standalone and overlap checks. This recovery is exploratory.
3. **Repeat the frozen pattern checks.** Reuse the existing Luna prompts, compare within each market and across the pool, and seek counterexamples. The additions produced zero new patterns. An old pair alone cannot earn a new interpretation. The runner separately tries the new comments when an old pair takes the only slot. No new pair passed the shared-decision and role gates. Sol remains available for up to three unresolved qualifying leads. No call was warranted.
4. **Diagnose missed secondary actions.** Inspect full passages behind accepted observations in both arms, first as a group, then with repeated accounts removed before proposing matches. Neither found a verified pattern. Check every eligible same-market pair separately with independent quote checks and a specificity review. An early version accepted a generic furniture transaction and asked individual witnesses to substantiate a plural claim. The final review requires a concrete common condition and lets each speaker supply up to three separate exact spans. It returned zero patterns in both arms. These changes followed inspection of the results and need validation on unseen data.

## Cost and timing

Monid ran 36 free searches and 33 free comment calls. The client checked zero pricing and returned zero cost. Collection took about 180 seconds across the three passes. Luna used 154 new requests costing an estimated **US$0.01011** and 249.6 summed API seconds including development attempts. Sol used zero requests. API durations are summed across concurrent workers. The cost estimate excludes the previous cached baseline.

## Recommendation

Keep the wider comment collection opt-in. Before broadening it, compare a generic search against a behaviour-led search with equal thread budgets. Score direct matches, independent accounts and useful recurring actions per thread. Prioritise checking whether a discussion actually addresses the selected decision before spending a comment lookup. A broad Singapore chat returned unrelated conversations despite passing the snippet filter. Preserve more than one supported action per source so secondary facts can be checked separately.

## Offline replay

With the original private caches present, run the following from the repository root.

```sh
.venv-collector/bin/python -m collector.behaviour_benchmark
.venv-collector/bin/python -m pytest -q tests/python
```

All network calls are opt-in. The runner supports `--live-monid` for free search and comment misses, `--live-luna` and `--live-sol` for billable model misses, and `--export` to refresh the JSON report. Private raw comments and account mappings stay out of the export. Public source links may contain channel handles. No website defaults changed.
