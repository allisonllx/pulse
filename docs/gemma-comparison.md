# Gemma 4 12B and Qwen 3.5 9B in Pulse

**Keep Qwen as the default.** Gemma recognised all ten interesting positives in the synthetic test, including five Qwen missed. It also accepted a weak shopping comparison in the original data. When each model generated and verified its own drafts, neither produced a publishable pair. See the [full case results](gemma-results.json).

## Fair comparison

I ran two separate tests. First, I compared the models on the **same 92 verifier inputs** from the [previous benchmark](verifier-evaluation.md). Then I let Gemma plan, retrieve and draft its own comparisons from the exact records used by Qwen. A fresh run changes the passages and claims the verifier sees, so those results are reported separately.

Both models were already installed in Ollama, in Q4_K_M quantisation. The tested model IDs were `6114515d63c1` and `56671c2ab938`. The client used loopback, thinking off, temperature 0, seed 31, the same 4,096-token context and 24 generated tokens per verifier answer. I verified that all 92 request payloads were identical except for the model name, and that no thinking text was returned. Model-specific tokenisers, chat templates and defaults can still differ. Qwen's saved answers were replayed and matched the previous recorded judgments. No collection, paid API or cloud inference was used.

The data covers 298 eligible links and 152 replies from the December 22 batch. The three subjects are known failure cases. Each model used the same split of 12 development and eight held-out synthetic examples per stage. The labels are editorial judgments and the evaluation author had seen these cases before testing Gemma. No prompts or scoring rules were tuned to the new results. Each classification saw its own inputs only.

## Synthetic benchmark

| Check | Qwen | Gemma | Qwen held out | Gemma held out |
| --- | ---: | ---: | ---: | ---: |
| Factual support | 20/20 | 18/20 | 8/8 | 7/8 |
| Answers the same question | 18/20 | 16/20 | 7/8 | 7/8 |
| Interesting difference | 15/20 | 20/20 | 6/8 | 8/8 |
| All checks | 53/60 | 54/60 | 21/24 | 22/24 |

Every error on this synthetic set was a false rejection. Gemma recovered five positive interest cases Qwen missed, including instrument access earned through maintenance and alternatives to travelling for specialist care. It also lost four cases that Qwen got right. Among them were two valid paraphrases (s1, s14) and the bicycle control's shared decision (c1). Both models missed c6 and c19. The net margin is one case. Perfect results on 20 deliberately balanced examples do not imply reliable editorial judgment on real posts.

The 92 inputs include 60 synthetic tests, 12 decisions on three original drafts, 12 decisions on three manual comparisons, six swapped-source checks and two additional factual checks for the bicycle control. The other two bicycle decisions are already in the 60 tests. Model decoding took 169.64 seconds for Qwen and 133.06 seconds for Gemma. Gemma emitted fewer tokens (552 versus 785). The local Gemma run took 868.04 seconds including loading, prompt processing and waiting. No matched wall-time speedup can be inferred from runs under different system loads.

## Same drafts and sources

| Original Qwen draft | Qwen | Gemma | Review |
| --- | --- | --- | --- |
| Running clubs | Reject | Reject | Both rejected an invented requirement to use an app. Gemma also rejected the schedule listing, whose last word is cut off. |
| Blind boxes | Reject | Accept | Both supported the two facts. Gemma accepted the question about availability today even though neither passage confirms current stock. |
| Coworking | Reject | Reject | Both rejected a claim that all shared desks prohibit calls. Gemma also rejected an inferred purpose for quiet areas in a truncated reply. |

Against the [previous strict review](reasoning-results.md), both agreed on five of six draft claims, with different errors. The shopping example shows why the count of accepted pairs is misleading. A [Japanese listing](https://tokyointerior-onlineshop.com/view/item/000000024788) describes six designs and a secret figure. A [Singapore promotion](https://www.instagram.com/reel/DeqnqqDkWPK) lists a plush toy at $12.90. Those details answer different questions and neither guarantees stock today.

Both models accepted all six manually prepared factual claims and rejected all six swapped citations. Gemma found all three manual pairs interesting while Qwen found none interesting. Both deemed all three incomparable. The [manual pairs](../config/verifier/editorial.json) are diagnostic examples, not indisputable labels. On the bicycle control, both recognised the facts and the practical interest of borrowing a bike versus getting a repair at home. Only Qwen recognised that both address the same question.


## Fresh generation from the same three topics

Gemma's initial planning request matched Qwen's apart from the model. I verified the input fingerprints against the previous run, retained the retrieval and source rules and let each model choose its own evidence. These are summaries of drafts. A post in a city forum does not establish the writer's residence or a national preference.

| Topic | What Qwen drafted in the original run | What Gemma generated | Outcome for Gemma |
| --- | --- | --- | --- |
| Running clubs | A Singapore schedule directory and an unsupported Seoul app requirement | “How can a person join a running group?” A [Bangkok discussion](https://www.reddit.com/r/bangkok/comments/1oqver6) mentions some groups with no application. An [Osaka reply](https://www.reddit.com/r/osaka/comments/1atucy9) suggests online signup and printing a QR code. | Gemma liked the idea but rejected both claims and comparability. Qwen accepted both claims when given the same passages and rejected both editorial checks. |
| Blind boxes | Six designs plus a secret figure versus a price for a different product | A [comment on an unboxing video](https://www.tiktok.com/@manganimist/video/7718931102383082783) describes feeling the package to identify the figure. | Gemma found no second example and abstained. |
| Coworking | A possible connection between quiet areas and social events, with a misread rule on calls | A [Tokyo listing](https://www.youtube.com/watch?v=ep9vD_ENlGI) mentions free Wi-Fi and charging. A [Japan-linked discussion](https://www.reddit.com/r/digitalnomad/comments/18g9qfk) mentions considering a comfortable apartment. | Both sources belonged to the same market. The deterministic check stopped the pair. The apartment comment also gives no evidence of free access. |

The running pair is the most useful new lead. It contrasts finding groups that allow walk-ins with a suggested registration process. The passages do not establish universal rules or whether a printed QR code is required. The models' disagreement is worth reviewing before turning these snippets into statements of fact.

Gemma produced one structurally valid cross-market pair versus Qwen's three. The fresh Gemma run took about 317 seconds, including 96 seconds for planning. Only one pair reached the verifier. The fixed-draft comparison is a better basis for comparing judgments. A separate Qwen cross-check on Gemma's running draft initially encountered a GPU memory error while both models were loaded. After the idle models unloaded and Qwen restarted alone, the check completed. All results were replayed from cache with generation disabled. The application defaults and public reports are unchanged.

## Recommendation

Use the source check to catch unsupported claims. Treat interest as a way to prioritise review. If we retrospectively take Qwen's support and comparability votes and Gemma's interest votes, the combination scores 58/60 on the synthetic set but still passes zero of the three original or three manually prepared pairs. The models were chosen after seeing the scores. This is a diagnostic calculation, not evidence of generalisation.

The recurring issue is rejection of valid material alongside acceptance of superficially plausible comparisons. A useful next test would label more real pairs independently, including examples that really answer the same narrow question. Score the decisions on those unseen cases before adopting a second model or paying for another service.

## Reproduction

Use the installed local models, collector environment, cached encoder and the original private December records. The commands below omit publication and thinking. The fixed-draft command reads the original Qwen split trials. If those trials are absent, first run the reasoning command with `--model qwen3.5:9b` to rebuild them.

```sh
for model in qwen3.5:9b gemma4:12b; do
  .venv-collector/bin/python -m collector.verifier_benchmark development --model "$model"
  .venv-collector/bin/python -m collector.verifier_benchmark holdout --model "$model"
  .venv-collector/bin/python -m collector.verifier_controls --model "$model"
done
.venv-collector/bin/python -m collector.reasoning running blindboxes coworking --batch 2026-12-22 --variant split --model gemma4:12b
.venv-collector/bin/python -m collector.verifier_controls --model qwen3.5:9b --draft-model gemma4:12b
```

On a 16 GB machine, let one model unload before switching to another. The benchmark records under `.worldview/reasoning/` are separated by model. The default Qwen paths remain compatible with prior runs. The cache key contains the model tag. If the underlying weights change under the same tag, use a fresh cache.
