# Milestone 3 · Cross-market discovery

**One especially useful contrast surfaced.** In two wedding dress discussions, shoppers describe different ways to get the right fit. One found the exact dress secondhand online. The other bought a custom dress and had it altered. This gives Pulse a concrete comparison to investigate. It says little about how common either behaviour is.

Luna retained **15 exploratory comparisons across four topics** from 23 distinct source URLs. Only two compared different responses to a problem, and just the dress pair had reported experience on both sides of that comparison. Ten paired a need or problem with an answer, and three highlighted something shared. **Zero had additional support on both sides.** A market identifies where a source was collected. It does not establish anyone's nationality, residence or location at purchase.

[All automated comparisons, source URLs, caveats and follow-up questions](market-results.json) · [Previous within-market experiment](hypothesis-discovery.md)

## What I would investigate

I checked the retained pairs against the stored excerpts. These are my editorial selections and interpretations. The links point to original threads or pages, which can include many speakers. No fresh content was fetched.

### Wedding dress rental · Who takes responsibility for fit?

In a [Japan discussion](https://www.reddit.com/r/japanlife/comments/1afa6px), a tall shopper expected difficulty locally and found the exact dress they wanted via an online resale marketplace. In a [South Korea discussion](https://www.reddit.com/r/korea/comments/fjyjn9), someone bought a custom dress online and still had it tailored.

The interesting distinction is **finding an existing match versus making a purchased dress fit**. Both are purchase alternatives adjacent to rental. Only the first shopper mentions height. The second account gives no reason for choosing purchase over rental. A useful next question is whether alteration flexibility changes the decision to rent.

### Coworking · A backup desk can replace two very different workplaces

A [Tokyo reviewer](https://koesiru.jp/ranking/56) tried coworking during a business trip because headquarters had no free seats. A [Jakarta testimonial](https://space.creya.co.id/coworking-space/jakarta-barat) describes using a workspace during home renovations. Luna grouped them under quiet working. The more interesting detail in the two answers is that **the usual desk temporarily disappeared** in both cases. The second account appears on a provider's own site. Whether temporary disruption drives short-term bookings is a hypothesis.

A second pairing caught a practical obstacle. A [Jakarta question](https://www.reddit.com/r/indonesia/comments/wn6xll) asks for access until at least 10 p.m. A [Chiang Mai reply](https://www.reddit.com/r/chiangmai/comments/1j2qzsi) says to get set up during business hours for 24-hour access. A directory could distinguish first-time entry from repeat access. The advice concerns different venues and does not establish their current policies.

### Secondhand furniture · Pickup can determine which marketplace is usable

A [Japan thread](https://www.reddit.com/r/japanlife/comments/1ilylp6) recommends peer sales groups when collection is feasible and secondhand stores otherwise. In a [South Korea thread](https://www.reddit.com/r/living_in_korea/comments/mk9j2m), a seller recounts a buyer hiring a truck driver to collect a bed. The first speaker is giving advice, despite Luna labelling the question as a request. The second describes an actual transaction. Could access to third-party pickup change which listings a buyer considers?

The other automated “different responses” pair compared a [Singapore shopper's assessment of a curated shop](https://www.reddit.com/r/singapore/comments/eyruuf) with [advice about a Japanese classifieds site](https://www.reddit.com/r/japanlife/comments/1ilylp6). It mixes experience and advice. It cannot establish a price difference between countries.

### Running clubs · Storage and changing facilities are separate needs

A [Thai commenter](https://www.tiktok.com/@bom_ber_boy/video/7553244725474708743) asks about leaving belongings. A [Seoul participant](https://kimsgotmoney.com/101) describes storage without a changing room, so runners should arrive dressed. For someone coming straight from work, knowing there is storage answers only part of the question. That use case is an interpretation. The Thai venue's facilities remain unknown.

Both additional comparisons reuse a single fee question on that Thai thread with two Japanese groups described as free. This is one question, with no evidence that the Thai group charges.

### Blind boxes and pet boarding · Two misses

No comparison passed for either topic. These diagnostic examples are **manual observations excluded from the 15**.

- A [Singapore-linked comment](https://www.tiktok.com/@manganimist/video/7718931102383082783) describes selecting packs by feel. A [Tokyo question](https://www.reddit.com/r/japantraveltips/comments/1rihma7) asks where to buy opened boxes. Both might help someone obtain a specific character. The shopper's comment passed supplemental validation, but Luna selected another candidate. The Tokyo thread was paired with a different commenter talking about duplicates and failed speaker review. The question does not prove a purchase.
- A [Singapore reply](https://www.reddit.com/r/singapore/comments/1612k4m) recommends a sitter. In a [Bangkok thread](https://www.reddit.com/r/bangkok/comments/1um1xiy), someone preferred a house-sitting service to a cat hotel. The Thai excerpt was paired with the Singapore parent about a bad boarding experience. The reply was available in the discussion pool but never paired with that Thai excerpt. This possible shared preference merits another check. Coverage is especially thin with only four Korean and six Thai threads.

## Six-topic run

| Expanded topic | Threads | Replies | Validated starts¹ | Reviewed pairs | Retained | Source URLs² | Estimated USD | API seconds |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Coworking | 166 | 61 | 9 | 11 | 5 | 8 | 0.01346 | 102.9 |
| Running clubs | 141 | 87 | 8 | 6 | 3 | 4 | 0.01180 | 76.6 |
| Blind boxes | 124 | 69 | 14 | 7 | 0 | 0 | 0.00889 | 73.5 |
| Pet boarding | 78 | 51 | 5 | 5 | 0 | 0 | 0.00550 | 53.4 |
| Secondhand furniture | 64 | 81 | 10 | 10 | 5 | 7 | 0.00900 | 85.6 |
| Wedding dress rental | 112 | 88 | 8 | 7 | 2 | 4 | 0.00715 | 62.3 |
| **Total** | **685** | **437** | **54** | **46** | **15** | **23** | **0.05579** | **454.3** |

¹ Includes supplemental starts. Distinct passages can come from the same thread.

² Distinct primary URLs represented among retained pairs. URLs do not establish independent authorship.

The input was the existing expanded sample for Singapore, Japan, South Korea, Thailand and Indonesia. No new Monid requests. Estimated incremental cost is based on 262 new cached Luna responses using Pulse's rate calculation. Previously cached discovery calls are excluded. Summed API seconds exclude local search and differ from elapsed time because topics ran concurrently. Each topic had a cumulative US$0.02 budget.

## What changed and what worked

1. **Validate before searching.** Luna extracts a single speaker's observation and a neutral description of the problem. A separate call checks both against the original passage. Code requires a continuous matching quote. The initial pass admitted 44 of 80 proposals. A supplemental pass using the earlier discovery method added 10 of 23.
2. **Search across markets by practical need.** Local multilingual MiniLM retrieves validated accounts, discussion passages and unrestricted neighbours, balancing other markets and suppressing repeated URLs per search. The initial pass returned 504 candidate slots. Wider model searches also considered the discussion pool, including alternative routes to the same outcome.
3. **Verify and label comparisons.** A first check required support for both sides. Of 56 drafts, nine failed support and one failed literal quote matching. A separate Luna review revisited the original passages, rejecting 25 weak links and six unsuitable voices. Pulse searched both markets for each side of each surviving draft, excluding both original threads and taking up to two other threads per search. Luna checked 107 candidate passages summed over the 15 retained pairs against the final claims. The same Japanese recommendation appeared as additional support in two comparisons. No confirmed crossover surfaced. Sparse retrieval makes absence of a match inconclusive.

| Search stage | Drafts | Reached final review | Retained |
|---|---:|---:|---:|
| Initial semantic shortlist | 29 | 23 | 5 |
| Wider discussion search | 12 | 11 | 5 |
| Supplemental starts | 6 | 4 | 2 |
| Targeted alternative routes | 9 | 8 | 3 |

The supplemental pass found the dress pair. A final bounded search ran only for topics still lacking a verified pair of different responses. It added three leads including the temporary coworking comparison. These stages were developed iteratively on the same topics. Counts are incremental and depend on stage order. The earlier experiment tested recurrence within a market, so its zero repeated patterns cannot serve as a baseline for 15 exploratory comparisons.

## Quality limits and recommendation

All 15 received Luna's middle interest grade, “useful”. It awarded zero standouts. The export prioritises two experienced responses to the same issue when scores tie. The editorial order here reflects my reading. Eight pairs have a role change or potential joined question and reply flagged in the export. Literal spans alone cannot validate speaker identity. For example, a [Seoul reply](https://www.reddit.com/r/seoul/comments/1lkg3ds) speculates about office membership, and a [Korean furniture guide](https://homesweethomejk.tistory.com/entry/vintage-interior-used-furniture-guide) slipped through as peer advice. Treat the JSON as a review queue.

**Next experiment.** Keep titles, replies and testimonials separate. Retrieve several candidate passages per source thread before deduplicating evidence by URL. Compare the top three alternatives with the current single choice under a fixed call budget. Measure missed useful pairs and speaker errors on new topics. Require multiple independent accounts on each side before investigating any market-level claim.

## Replay

From the repo root with the private expanded sample, coverage labels, earlier response caches and local multilingual MiniLM weights present, run the following.

```sh
.venv-collector/bin/python -m collector.market_discovery
.venv-collector/bin/python -m pytest -q tests/python
```

The default run only uses cached Luna responses. Adding `--live` permits billable cache misses. `collector.market_report` alone regenerates `.worldview/behaviours/markets/summary.json` from completed results. The checked-in [snapshot](market-results.json) excludes the raw passages and quote fields. The website and earlier within-market pipeline are unchanged.
