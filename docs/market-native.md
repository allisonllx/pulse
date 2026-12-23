# Luna function calling vs bounded ReAct

**Recommendation.** Keep [bounded ReAct](market-react.md) as the current option. Native calling found a clearer example of dress-fitting constraints, but added fewer leads at higher cost. Both approaches had the same best score and neither corroborated a comparison on both sides.

[Native results with source links and tool attribution](market-native-results.json) · [ReAct reference](market-react-results.json) · [Local tools](../collector/market_tools.py) · [Runner](../collector/market_native.py)

## Matched comparison

Both follow-ups start independently with the same 15 Milestone 3 leads and 54 validated observations. Both use the frozen 685 threads and 437 replies across Singapore, Japan, South Korea, Thailand and Indonesia. Each topic gets up to three rounds, three actions and three proposed comparisons per round. Both use GPT-6 Luna with reasoning effort set to none, local multilingual MiniLM and the same pair, role, literal quote, challenge and interest checks. The native run changes the tool menu, planning prompt and the way results are presented together. The experiment cannot attribute the difference to the API alone.

| Topic | Starting leads | ReAct added | Native added |
|---|---:|---:|---:|
| Coworking | 5 | 0 | 0 |
| Running clubs | 3 | 0 | 0 |
| Blind boxes | 0 | 2 | 0 |
| Pet boarding | 0 | 0 | 0 |
| Secondhand furniture | 5 | 0 | 1 |
| Wedding dress rental | 2 | 2 | 2 |
| Total | 15 | 4 | 3 |

| Follow-up metric | ReAct | Native |
|---|---:|---:|
| Executed actions | 54 | 54 |
| Proposed comparisons | 36 | 20 |
| Leads retained by round | 2 / 2 / 0 | 2 / 0 / 1 |
| Total including starting leads | 19 | 18 |
| New leads with two experiences | 2 | 2 |
| Highest added interest score | 5/8 | 5/8 |
| Additional support on both sides | 0 | 0 |
| Discovery model requests | 97 | 71 |
| Estimated discovery USD | 0.019223 | 0.024143 |
| Summed discovery API seconds | 176.2 | 233.6 |

The native arm retained three of 20 proposals. Seven failed practical fit, four failed speaker review, four selected IDs outside the permitted pairing, one lacked support and one consisted entirely of advice. Only one retained source pair overlapped with ReAct. Luna rated every addition in both arms useful and gave each 1/2 on novelty. The editorial call sees the original passages, answers, question and roles without method labels. It is the same model, and these six familiar topics provide no independent test of generalisation.

## Source audit

- **Dress fitting, 5/8.** The earlier [Singapore thread](https://www.reddit.com/r/asksingapore/comments/1lmjd64) mixed a title with a potential reply. Keyword search found a [Tokyo buyer](https://www.reddit.com/r/tokyo/comments/1htt5ke) reporting ¥1,000 per dress and a maximum of four per appointment. A [Thai buyer](https://www.youtube.com/watch?v=6-WOTL1ADXE) says only some dresses might be available to try. Which dresses are eligible and how many trials a shopper can afford are different constraints. The Japanese excerpt cuts off during the discussion of a possible credit, so omit any refund terms.
- **Secondhand furniture, 4/8.** Keyword search connected a [Bangkok request](https://www.reddit.com/r/expatsinbangkok/comments/1lto4r0) for distinctive but functional used furniture with an [Indonesian account](https://www.reddit.com/r/indonesia/comments/72l82o) of a family workshop offering refurbished antiques and custom work. One is demand and the other describes supply. The same pairing failed speaker review earlier in the run. I would withhold it as evidence of buyer behaviour.
- **Buying a dress elsewhere, 4/8.** Both arms found the [Japan discussion](https://www.reddit.com/r/japanresidents/comments/1rw7tdy) of buying in the UK and [Korea discussion](https://www.reddit.com/r/korea/comments/fjyjn9) of buying online and tailoring. Only one account mentions dissatisfaction. The model's common question assumes too much.
- **Blind boxes.** The native arm missed the earlier shopping and perceived-value pairs. It did retrieve [selecting packs by feel](https://www.tiktok.com/@manganimist/video/7718931102383082783) alongside [asking about opened boxes](https://www.reddit.com/r/japantraveltips/comments/1rihma7). Speaker review again rejected the pairing.

The linked pages identify source discussions. All checks use saved excerpts. No example establishes national preferences.

## Tool use

The Responses API returns native function calls. Pulse validates the tool, anchor, known IDs and arguments locally, then returns each result with its matching call ID. Calls outside the action budget are skipped. The model selects comparisons from eligible passages. The verifier can still reject them. The next round sees the outcomes and prior searches. One excess request was skipped.

| Tool | Executed | Local behaviour |
|---|---:|---|
| search | 31 | Multilingual semantic search in other markets |
| compare_markets | 10 | Up to three distinct threads per market for a common query |
| read_source | 6 | Full cached parent and individual replies. A question boundary is tentative |
| search_keyword | 6 | Literal multilingual phrases with Unicode normalization, thread counts and matching excerpts |
| count_evidence | 1 | Screen the balanced shortlist with Luna, validate exact spans and count supporting and opposing threads |
| inspect_thread | 0 | Rank other passages in a known thread |

Both native-only pairings appeared in keyword search results. That does not establish that keyword search caused the improvement in the dress example. Source reads can recover cached context but cannot reconstruct missing authorship. The evidence count screened 15 threads about the economics of buying a wedding dress. One [Japan-linked reply](https://www.reddit.com/r/japanresidents/comments/1rw7tdy) described flying to South Korea to buy a dress because it was reportedly cheaper than renting locally. No explicit opposing account was identified in that shortlist. Neither distinct authorship nor sample-wide prevalence follows from this count.

## Costs and reproduction

The previous results were reused. New discovery and three assessment calls together cost an estimated **US$0.024446** over 74 model requests and 239.5 summed API seconds. Model requests can contain multiple local actions. Parallel execution, local embeddings and machine load make summed API seconds different from wall time. Costs use Pulse's existing rate estimates. No new collection took place.

With the private expanded sample, Milestone 3 caches, local MiniLM weights and saved native responses present, run from the repository root.

```sh
.venv-collector/bin/python -m collector.market_native
.venv-collector/bin/python -m collector.market_native_eval
.venv-collector/bin/python -m pytest -q tests/python
```

The default is cache-only. Adding `--live` permits billable misses with a cumulative estimated $0.02 budget per topic. Tool calls and verification use the same per-topic ledger. Private traces stay in `.worldview/behaviours/markets/native/`. The saved report lists the eligible retrieval tools for each accepted pair. The website and prior experiments are unchanged.
