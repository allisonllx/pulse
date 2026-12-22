# Does better retrieval produce more interesting comparisons?

**One genuinely promising lead emerged.** Pulse automatically found two ways buyers try to get a particular collectible. One commenter chose packs by touch. A Tokyo discussion suggested buying the exact item online. The final pipeline passed two topics out of three, up from zero. The second pass, about running clubs, was less surprising. Searching for two alternative answers alone passed zero.

[Case-by-case results, sources, votes, latency and cost](retrieval-results.json) · [Previous Luna benchmark](luna-comparison.md)

## What changed

I reused the December 22, 2026 snapshot of 298 eligible links and 152 replies, the same three cached Luna plans and the local multilingual encoder. No new posts were fetched. GPT-6 Luna drafted and verified every variant with reasoning off. Each final shortlist held at most eight excerpts, two per market and one per URL. The verifier still requires two supported claims, comparability and interest. The subject, source binding, different-market, duplicate, wording and number checks still run before model verification.

The first test changed retrieval alone. Later experiments addressed observed failures. The selector changed both the allowed output and the drafting instructions. The last experiment changed wording after retrieval. These are exploratory runs on familiar topics. There was no tuning by country, source ID or topic. The previously noticed blind-box lead was known during development, so rediscovering it does not establish generalisation.

| Variant | Hypothesis and outcome | Accepted | Elapsed | New cost (USD) |
| --- | --- | --- | ---: | ---: |
| `split` | Original question-only search. Both complete drafts missed comparability and interest. No blind-box pair. | None | 55.3 s originally | 0 |
| `paired` | Search both planned answers independently, then maximise joint scores across markets. Retained 19/24 baseline passages. Two drafts chose the same market twice. | None | 22.1 s | 0.000568 |
| `cross` | Keep the paired pools identical and let Luna choose only valid cross-market pairs or abstain. All six facts passed. Two questions still failed comparability. | Running | 16.3 s | 0.000894 |
| `question-cross` | Test that same selector against the original eight passages. The running pair failed interest. | None | 14.7 s | 0.000900 |
| `wide` | Expand to 40 diverse candidates per topic, alternating posts and replies. Have Luna rank possible matches before drafting from eight. The blind-box search missed a useful reply after choosing another from its thread. | Coworking | 14.1 s | 0.001889 |
| `retry` | Start with `cross`. When verification fails, search once more using the draft's question. Let multiple replies compete until final selection. Recovered a better blind-box pair, but both summaries failed support. | Running | 47.6 s | 0.001401 |
| `restated` | After `retry`, if only support fails, rewrite each failed fact independently using just its question and excerpt. Check all four votes again. | Running and blind boxes | 6.7 s | 0.000157 |

The runs shared a response cache. The last row paid for just two rewrites and four checks. Its time and incremental cost do not describe a fresh pipeline. Across the six new experiments, 68 API calls took 74.1 seconds of request time and cost an estimated **$0.005808** at [standard token rates](https://developers.openai.com/api/docs/models/gpt-6-luna), including cache writes. Summing the distinct calls needed by the final pipeline gives 34 requests, 36.4 seconds of recorded API time and about $0.00268 for all three topics, compared with 12 requests, 14.9 seconds and $0.00091 for the original. Local embedding and loading time varies. These estimates exclude any account credits. The original 60 synthetic tests were unchanged and do not measure retrieval.

## Results against the excerpts

### Blind boxes — the clearest gain

The original eight contained [a Tokyo discussion](https://www.reddit.com/r/japantraveltips/comments/1rihma7) about opened goods, but no second method. The paired search still found just one practical answer. The broad search picked reply 2 from a Singapore-linked thread, excluding reply 7 from that URL.

The follow-up used Luna's own narrower question about reducing uncertainty. It surfaced [reply 7 on the unboxing video](https://www.tiktok.com/@manganimist/video/7718931102383082783) together with the Tokyo passage. No source IDs were supplied as targets. Luna judged the pair comparable and interesting, then rejected both initial paraphrases. The first was close to the original and may have been a false rejection. The second conflated opened items sold in stores with the separate advice to buy a specific item online.

The final generated claims were “The speaker says they get the ones they want by buying packs they can feel.” and “You can buy a specific blind-box item online.” Both passed. The practical difference is whether the buyer tries to identify the item through its packaging or bypasses the random purchase. The first person reports their own experience. The thread's Singapore connection does not establish that person's location or how often this works.

### Running clubs — useful, modest novelty

Originally Luna compared personalised coaching with a coach's athletic background. The accepted draft instead linked [Jakarta's DKRC](https://dkrc.club/jakarta), advertising weekend long runs and weekly coached strength training for all levels, to [Japan's RDC](https://club.rdc-run.com), describing pace and load groups with individual coaching advice. This helps a runner decide which questions to ask about training. The offerings could coexist. Both sources were already in the original shortlist, so the revised selection is the main gain here.

### Coworking — leave unpublished

The original and final pipelines both failed to establish a strong contrast. The last attempt paired a [Japanese café's telework booth](https://www.youtube.com/watch?v=_fHrJi0upZ0) with a [Bali workspace roundup](https://www.reddit.com/r/bali_live/comments/1kn6jht) mentioning private offices. The verifier accepted the individual claims and interest but rejected comparability. The separate wider search did pass a [Korea discussion of room sizes](https://www.reddit.com/r/korea/comments/qzt9gn) and a [Tokyo soundproof booth listing](https://e-office.space/spaces/kanto/tokyo/shinjukuku/takadanobaba-by-ispace). This reads like an amenities list. I would not count it as a strong insight or combine the best results across runs.

## Recommendation and reproduction

Keep `restated` experimental and test it on unseen topics before making it the default. Treat its output as leads for review. The same model drafts and grades, and a second attempt can raise acceptance without improving truthfulness. Independent reviewers should judge novelty, comparable scope and whether each source actually supports its claim.

The original private records, cached encoder, Luna plan and baseline split artifact are required. From the repository root, replay without spending or publishing anything.

```sh
.venv-collector/bin/python -m collector.luna_benchmark --variant restated
```

The other experimental variant names are listed above. A missing answer stops the replay. Adding `--live` permits sending excerpts to OpenAI and paying for missing answers. New retrieval variants use a conservative one-cent estimate per invocation. The original baseline, default local model, public reports and UI are unchanged. All seven output sets matched a network-disabled replay, including selected excerpts and verdicts. The original run hash and the shared verifier hash are in the case log.
