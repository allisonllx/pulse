# GPT-6 Luna, Qwen 3.5 9B and Gemma 4 12B in Pulse

**Keep Qwen as the free default.** Luna matched all 60 synthetic labels and let one hand-written comparison through. All three models produced zero accepted comparisons from scratch. The most actionable finding was in retrieval. Across nine lists of eight passages, no model saw both sources for any of the three hand-written examples.

[Case predictions, source IDs, links and timings](luna-results.json) · [Local baselines](gemma-comparison.md) · [Original protocol](verifier-evaluation.md)

## What stayed fixed

I used the December 22, 2026 snapshot of running clubs, blind boxes and coworking spaces, with 298 eligible links and 152 replies. The source fingerprints matched across runs. There was no new collection, prompt tuning, threshold change or publication. These topics were already known failure cases.

I replayed the local models from their saved runs. For every one of the 92 unique fixed inputs, I matched Luna's instructions, user text, JSON schema, temperature and output limit against both local request caches. All classifiers received one example at a time without labels or earlier votes. Luna used the Responses API with reasoning disabled, zero reported reasoning tokens and strict structured outputs. Ollama used seed 31 and a 4,096-token context. The hosted model has different tokenisation, defaults and context, and no matching seed was set. An offline replay reproduced all Luna predictions and draft selections. This checks reproducibility of saved outputs, not sampling stability.

## Experiment 1 — isolated judgments

**Hypothesis.** A stronger verifier could recover the positive examples the local models missed without letting false claims through.

| Correct predictions | Qwen | Gemma | Luna |
| --- | ---: | ---: | ---: |
| Factual support | 20/20 | 18/20 | 20/20 |
| Both answer the question | 18/20 | 16/20 | 20/20 |
| Interesting difference | 15/20 | 20/20 | 20/20 |
| Development | 32/36 | 32/36 | 36/36 |
| Held out | 21/24 | 22/24 | 24/24 |
| Overall | 53/60 | 54/60 | 60/60 |

Each stage had ten positive and ten negative cases. Luna got both comparisons that both local models rejected incorrectly. Late returns can trigger a fee or a suspension (c6). Instructions can direct someone to queue at an entrance or exit (c19). The latter example is useful because two answers can be directly comparable and still mundane. All local errors on this set were false rejections. Interest labels reflect editorial judgment. The holdout was frozen before the run, but the authors had seen it in earlier experiments.

## Experiment 2 — identical real drafts and controls

**Hypothesis.** Better isolated judgments would prevent unsupported comparisons and rescue usable examples in actual posts.

| Fixed test | Qwen | Gemma | Luna |
| --- | ---: | ---: | ---: |
| Original Qwen drafts accepted | 0/3 | 1/3 | 0/3 |
| Hand-written comparisons accepted | 0/3 | 0/3 | 1/3 |
| Hand-written factual claims supported | 6/6 | 6/6 | 6/6 |
| Wrong-source swaps rejected | 6/6 | 6/6 | 6/6 |
| Bicycle positive control passed | Yes | No | Yes |

The 92 unique inputs consist of the 60 synthetic tests, 12 decisions on original drafts, 12 on manual drafts, six swaps and two additional bicycle facts. The other bicycle votes reuse synthetic inputs. Each complete pair needs two supported claims, a shared question and an interesting difference.

**A correct rejection can hide a mistake.** Qwen asked where a toy could be bought today. A Japanese listing described six designs and a secret variant. A Singapore promotion quoted a plush toy price. Neither verified availability today. Gemma passed the pair. Luna accepted both claims and the shared question, then rejected it solely for low interest. It missed the unsupported time condition.

**A candidate that Luna recovered.** Given the [hand-written examples](../config/verifier/editorial.json), Luna accepted a [Tokyo listing](https://comolu.jp/facility/tokyo/tokyonihonbashi) offering private rooms from 15 minutes and a [Bangkok recommendation](https://www.reddit.com/r/bangkok/comments/1vcdjmb) describing a 24-hour workspace free after registration. The former helps with a short private call, the latter with after-hours access. The sources describe different attributes and have different authority. Review is warranted before publication. Both local models rejected comparability. Luna also recognised the comparison between a minimum-spend promotion and a direct purchase, but rated it uninteresting.

## Experiment 3 — independent generation

**Hypothesis.** With the same planning input, local multilingual retrieval and four checks, Luna could find stronger comparisons itself. Each model planned a practical question, retrieved up to eight passages with at most two per market and selected evidence by ID. Model-specific questions led to different evidence. The following are draft summaries.

| Topic | Qwen | Gemma | Luna |
| --- | --- | --- | --- |
| Running clubs | Compared a schedule with an unsupported app requirement. | Found no-application groups and online signup with a QR code. Rejected both facts. | Compared [individual advice in Japan](https://club.rdc-run.com) with [instruction from a former athlete in Seoul](https://data.seoul.go.kr/dataList/OA-22992/F/1/datasetView.do). Rejected the first claim, comparison and interest. |
| Blind boxes | Compared product variants with price. | Found a comment about feeling a pack. No second example. | Found a Tokyo discussion of opened goods. No second example. |
| Coworking | Misread the call policy for two zones. | Chose two sources from one market. | Correctly extracted a [reserved soundproof booth](https://e-office.space/spaces/kanto/tokyo/shinjukuku/takadanobaba-by-ispace) and a [choice of desks or private offices](https://servcorp.co.th/th/coworking). Rejected comparability and interest. |
| Accepted | 0/3 | 0/3 | 0/3 |

Luna's running draft implied that personal advice comes after training. The passage sequences drills and training but does not specify when advice is given. The draft also assumes beginners and contrasts a teaching method with a coach's background. Those can coexist. For coworking, both privacy examples were supported, but the excerpts give little information about the trade-off. The factual checks passed three of four claims on Luna's two complete drafts. There are too few examples to estimate a hallucination rate.

### Where the evidence went missing

For each topic I checked whether the two manual source IDs appeared in each eight-passage list. Luna retrieved one running source. The other eight lists contained neither target source. Different planned questions explain some of this. These six hand-picked sources are diagnostic examples, not an exhaustive relevance set.

The strongest lead comes from two separate runs. Luna found [a Tokyo discussion of buying opened items](https://www.reddit.com/r/japantraveltips/comments/1rihma7) (JP19.0). Gemma found [a comment on a Singapore-linked unboxing](https://www.tiktok.com/@manganimist/video/7718931102383082783) about choosing packs by touch (SG15.7). Both concern reducing uncertainty about which character a buyer gets. One removes the mystery by buying opened goods. The other tries to infer the contents before opening. No single list contained both. This is a retrospective lead, not an automated finding. The comment does not establish the buyer's location or a national buying habit.

**Next experiment.** The planner already writes two proposed answers. The current retrieval function embeds only its question and the topic. Compare that baseline with searches for each answer separately, merging and deduplicating within the same eight-passage budget. Freeze the evaluator and measure how often both sides of independently labelled comparisons reach it on new topics. Measure unsupported claims and final acceptance separately. Better evidence coverage alone cannot fix an ill-posed question.

## Cost and timing

The key listed Luna. [GPT-6 Luna has no standard free tier](https://developers.openai.com/api/docs/models/gpt-6-luna). [Complimentary tokens](https://help.openai.com/en/articles/10306912-sharing-feedback-evaluation-and-fine-tuning-data-and-api-inputs-and-outputs-with-openai) require specific account settings and available quota. Neither was confirmed. No settings changed. Requests sent saved excerpts to OpenAI with `store=false`. The following are estimated standard prices before credits, based on [published rates](https://developers.openai.com/api/docs/pricing) and [cache write accounting](https://developers.openai.com/api/docs/guides/prompt-caching).

| Luna stage | Requests | Input | Output | API seconds | Estimated USD |
| --- | ---: | ---: | ---: | ---: | ---: |
| Fixed tests and controls | 92 | 16,596 | 1,248 | 100.571 | 0.0022836 |
| Fresh generation and checks | 12 | 6,067 | 484 | 14.902 | 0.0009070 |
| Total | 104 | 22,663 | 1,732 | 115.473 | 0.0031906 |

The input count includes 2,332 30-minute cache writes. The fresh run took 55.305 seconds including local retrieval and encoder startup. Local fixed-test decoding took 169.64 seconds for Qwen and 133.06 seconds for Gemma, excluding queueing and prompt processing. These timings measure different things and cannot establish a speedup.

## Reproduction

Use the collector environment, original private evidence, cached encoder and Qwen split drafts from the [local benchmark](gemma-comparison.md#reproduction). The default command replays cached calls and stops on any missing response.

```sh
.venv-collector/bin/python -m collector.luna_benchmark
```

Adding `--live` sends missing requests to OpenAI using `OPENAI_API_KEY` from the environment or ignored `.env.local`. A conservative per-invocation estimate stops new requests before $0.02 at the documented rates. This is a client-side estimate, not an account billing cap. Regular Pulse scans and local reasoning commands cannot select Luna.
