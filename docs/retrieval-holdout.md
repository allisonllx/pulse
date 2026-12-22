# Pulse retrieval holdout · 22 December 2026

**The new pipeline produced more reviewable leads. Neither accepted comparison makes a strong case for a country-level difference.** Luna passed two of three topics with the new approach and zero with the original. In my review, one pass was an amenities list and the other mixed two different decisions.

[Topic definitions](../config/verifier/retrieval-holdout.json) · [Frozen checksums](../config/verifier/retrieval-holdout.sha256) · [All generated claims, source links and votes](retrieval-holdout-results.json) · [Earlier development results](retrieval-comparison.md)

## Test design

I chose three topics absent from Pulse's previous research reports, benchmark configuration and model calls. Unseen refers to Pulse experiments. The model's training exposure is unknown. The three subjects and their translations were set before searching. I recorded checksums for the ten pipeline files and the input configuration, then verified them before scoring and again after replay. There were no changes to retrieval, planning, prompts, verification, thresholds or the retry policy. No topics were replaced.

Each topic received six searches per market across Singapore, Japan, South Korea, Thailand and Indonesia, plus ten attempts at collecting discussion threads. The indexed searches included an English control, a local query and four site-specific queries. Monid returned results for all 90 searches. Its free endpoints returned comments on 22 of 30 attempts. No paid collection fallback was used.

| Topic | SG | JP | KR | TH | ID | Eligible links | Replies |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Pet boarding | 6 | 14 | 2 | 6 | 12 | 40 | 57 |
| Secondhand furniture | 13 | 12 | 7 | 5 | 8 | 45 | 66 |
| Wedding dress rental | 19 | 18 | 17 | 13 | 6 | 73 | 92 |
| Total | 38 | 44 | 26 | 24 | 26 | 158 | 215 |

The two arms shared one set of Luna plans and the same 158 distinct links and 215 replies. Both used GPT-6 Luna for generation and verification with thinking off. Every final pool had eight passages, at most two per market and one per link. The checks covered both individual claims, comparability and interest. Same-market pairs were stopped before the model checks.

| Outcome | Original `split` | New `restated` |
| --- | ---: | ---: |
| Final pairs from different markets | 1/3 | 3/3 |
| Passed all checks on first attempt | 0/3 | 1/3 |
| Passed after all allowed steps | 0/3 | 2/3 |
| Standalone model calls | 8 | 32 |
| Recorded API time | 13.1 s | 46.4 s |
| Run time including local retrieval | 48.7 s | 56.4 s |
| Estimated standalone USD | 0.000742 | 0.002290 |

The final pools shared 8 of 24 passage IDs with the originals. The redesigned arm also had a constrained pair selector, two follow-up searches and one source-only rewrite. Its extra attempts and different selection procedure prevent attributing the increase to retrieval alone. The original ran first, and the second run reused the planner and local embeddings. Cached wall times are a poor guide to a fresh deployment.

## What actually changed

### Pet boarding · accepted on the first attempt

The original paired two Tokyo facilities. The new result compared a [Jakarta-linked discussion](https://www.instagram.com/p/CrKTwHIPEOG) mentioning grooming bundled into higher-priced stays with [a Bangkok hotel's listing](https://petrelaxhotel.com) advertising cage-free rooms, room cameras and video calls.

**Review.** Grooming versus remote check-ins could help an owner draw up a checklist. The question broadened from keeping a pet engaged to any amenities. The first passage mixes a caption and an informal price comment. It does not establish standard local prices. Neither passage rules out the other service, and the two markets cannot be characterised by these examples.

### Secondhand furniture · accepted after a follow-up and rewrite

The original picked two Korea-linked posts. The new first draft compared hiring a truck with finding listings that offer pickup. Luna rejected it for low interest. A second search found a different reply in the same Japan-linked thread. The resulting comparison put [a buyer hiring a truck to collect a bed](https://www.reddit.com/r/living_in_korea/comments/mk9j2m) alongside [a suggestion to look for discarded items on trash night](https://www.reddit.com/r/japanlife/comments/1ilylp6).

**Review.** The first draft of the new reply explicitly mentioned furniture. The reply itself only mentioned discarded items, so the rewrite removed the unverified detail. That improved attribution. It also exposed a weakness in the remaining checks. Finding a discarded item and transporting an agreed purchase are different problems. I would hold this one back even though Luna passed it. The comment gives no evidence about local rules or typical behaviour.

### Wedding dress rental · rejected by both

The original paired a tall shopper's purchase with a boutique fitting technique. The new follow-up found two ways shoppers bought dresses. One [Japan-linked account](https://www.reddit.com/r/japanlife/comments/1afa6px) described buying secondhand through Stillwhite. A [Korea-linked account](https://www.reddit.com/r/korea/comments/fjyjn9) described buying a custom dress online and having it tailored. Luna accepted both facts and comparability but rejected novelty.

**Review.** Both stories moved from rental to purchase. The multilingual subject match admits some broader wedding dress content. I left it unchanged and counted this as a miss.

## Interpretation and cost

The country constraint eliminated two mechanical failures on this sample. The remaining problem is whether the selected actions answer the user's original question closely enough to teach them something useful. The same model proposed and scored the comparisons. This is one small holdout, and my review was unblinded. I would keep the new pipeline for generating candidates and require a human review before publishing.

The 39 unique Luna requests used 19,384 input tokens and 1,310 output tokens. The shared planning request was billed at most once across the two arms. The estimated total at [standard Luna rates](https://developers.openai.com/api/docs/models/gpt-6-luna), including cache writes, was **$0.002791475** before credits. Monid reported zero USD for collection. No reports were published.

## Reproduction

The private reports and response cache are under `.worldview/retrieval-holdout/`. The raw query cache lives under `.worldview/monid/2026-12-22/`. The public case log omits raw excerpts. Using the original checkout, collector environment and cached encoder, replay with the following command.

```sh
.venv-collector/bin/python -m collector.retrieval_holdout
```

The default runner stops on a cache miss. The optional `--live` flag allows missing Luna requests against the saved evidence with one shared estimated US cent per invocation. Both arms reproduced their saved predictions and source IDs under a network-disabled replay. Rebuilding all three reports from the Monid cache also matched the originals.
