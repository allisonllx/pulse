# Can Qwen discover useful cross-market comparisons?

See the [follow-up thinking-mode comparison](thinking-evaluation.md) for the same inputs with local Qwen thinking enabled.

**No verified gain on the three test topics.** Both the baseline and final approach produced zero usable pairs. Qwen found more specific material, especially about coworking layouts. It introduced unsupported details in three of six final draft statements. Its verifier also rejected a known-good comparison. I recommend keeping this experimental and limiting it to source discovery.

| Method | Topics with a draft | Topics with an accepted pair | Fully supported draft claims | Approx. seconds |
| --- | ---: | ---: | ---: | ---: |
| Frozen Phase 2 | 0/3 | 0/3 | No claims | 16.43 |
| Decision first, search hypothetical answers (5) | 3/3 | 0/3 | 3/6 | 504 |
| Decision first, search the question itself (6) | 3/3 | 0/3 | 3/6 | 749 |

The figures include queueing, and the baseline never reached generation. The two answer-generation runs reused the same plan. Times include that plan once per method to show the work required for a standalone run.

Pulse replayed the same 22 December 2026 data from [Phase 2](phase2.md). The three topics were unseen in the original test. These are now **known failure cases**. No prompt contains the examples in the Phase 2 write-up, topic-specific rules or market-specific expectations. The evaluation uses the [previously recorded rubric](reasoning-evaluation.md).

## Frozen comparison

I verified the eight original file hashes before changing the experiment, then recomputed both comment depths and compared the complete results with the original insights JSON. All matched. The new runs use the larger depth. The input hashes below cover the eligible records including their text and replies. All times are seconds of wall time on this machine, including queueing. Replay used the existing vector cache. The first baseline run includes startup.

| Topic | Links | Replies | Semantic candidates | Passed wording | Leads | Seconds | Input SHA-256 prefix |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| Running clubs | 93 | 49 | 10 | 0 | 0 | 15.406 | `8d7eeca0c4e1` |
| Blind boxes | 103 | 71 | 9 | 0 | 0 | 0.550 | `eeff33fd96f3` |
| Coworking spaces | 102 | 32 | 61 | 1 | 0 | 0.478 | `2fe4b58b2f28` |

The frozen baseline uses multilingual embeddings and a literal action check. Only a [Bali thread](https://www.reddit.com/r/bali_live/comments/1kn6jht) describing a budget-friendly workspace survived both. There was no pair to send to generation. No depth, novelty or accuracy score is defined for an abstention.

## Experiment log

Each run used cached data, local multilingual MiniLM and local Qwen 3.5 9B via Ollama. Qwen performs explicit planning in structured output with `think=false`, seed 31, temperature 0 and a 4,096-token context. This tests the order of discovery and verification. It does not measure the effect of enabling Qwen's separate thinking mode. The prompt cache stores the model tag, payload, parsed output and timing privately. Two timed-out requests had no usable output. Concurrent GPU use, prompt length and cold embedding loads make the timings unsuitable as speed benchmarks.

| Test and hypothesis | Result and trade-off | Seconds |
| --- | --- | ---: |
| 1. Ask for three hypothetical practices using only the topic name. This maximizes freedom to imagine unexpected uses. | For running clubs Qwen proposed stretching leather with shoes and using a heavy club as a doorstop. Top similarity in the retained pool was 0.347. Stopped before synthesis. No coworking run. | Running plan 97.52 + retrieval 11.30. Blind boxes timed out at 420. |
| 2. Ground the topic with three unranked excerpts per market and allow abstention. | Returned an empty list for all three. Better topic context gave no leads. There was nothing to retrieve or check. | Running 386.77, boxes 134.92 after a 420 timeout, coworking 84.27. |
| 3. Separate brainstorming from rejection. Request a lead for each topic using two excerpts per market. | **0/6 usable IDs**. Qwen wrote descriptions into the ID fields. It compared two Singapore clubs, two Tokyo stores, and attributed one office's coffee to another. Rejected all three. | 481.56 combined, including 70.30 decoding. |
| 3a. Recover broken IDs by searching the entire corpus for each proposed detail. | The closest passage for the Workcentral claim was in Japan. The Heylo registration post ranked third. No safe automatic relinking. | 18.659 |
| 3b. Add character TF-IDF over the ID description plus claim to the dense score. | Recovered both Singapore clubs, still in the same market. The top coffee result was the wrong venue for the proposed claim. No accepted pairs. | 0.999 with dense scores cached |
| 4. Constrain each ID to its own topic and test source swaps before a second Qwen call. | **6/6 real IDs**, three different-market pairs. Two failed the similarity swap and one failed number tracing. No pair reached the second model call. | 179.28 combined, including 75.44 decoding. Checks 16.436, 6.550, <0.001 in topic order. |

### What the actual drafts reveal

Scores are an editorial review of the proposed text against the saved passages. D, N and R stand for depth, novelty and relevance on the 0–2 scales. Facts count fully supported paraphrases out of two. An invented relationship in the question is tracked separately. The assessment is by one reviewer with access to the outcomes. There was no independent human panel.

| Test 4 draft | D | N | R | Facts | What would have misled the reader |
| --- | ---: | ---: | ---: | ---: | --- |
| [Singapore](https://www.instagram.com/p/DTIGdbwE6F-) app registration versus [Seoul](https://sports.seoul.go.kr/main/board/15/7801/board_view.do) free participation | 1 | 1 | 1 | 1/2 | An instruction to register became a requirement. Free participation does not establish walk-in entry. The features can coexist. |
| [Singapore](https://kenshop.sg/products/singapore-bus-stop-blind-box-series-1-individual) bus stop model dimensions versus [Tokyo](https://gotoptoy.com/ja/blogs/news/toptoy-to-open-first-retail-store-in-japan-at-sunshine-city-tokyo) limited release date | 0 | 0 | 1 | 2/2 | Size and release date answer different questions. Both facts are traceable even though the semantic swap rejected them. |
| [Sumida](https://tso-tokyo.jp) drop-in price versus the floor of [a Seoul office](https://www.instagram.com/p/DGulmRgsLns) | 0 | 0 | 1 | 0/2 | A starting price of ¥165 per 30 minutes became a fixed price. The floor came from [another operator](https://www.executivecentre.co.kr/coworking). |

In test 4, three of six draft statements had unsupported details or qualifiers. No draft established a recurring pattern. Even the correct Korean eligibility statement scored closer to the English Singapore text (0.338) than to its Korean source (0.249). Similarity alone is a poor entailment test.

### Transfer and error diagnosis

Test 4 also ran unchanged on **matcha cafés and microdramas**, earlier development topics. The combined planner took 186.64 seconds, retrieval and swap checks took 15.061 and 5.389, and the shuffled verifier took 152.52. Both pairs passed the vector checks and failed the model check. Qwen turned a café sourcing tea into the customer sourcing tea. It paired microdrama training with a fictional robot matcha café attributed to an article about Seoul's short dramas. The separate verifier rejected that robot claim, but accepted an exact training duration missing from the clipped passage and selected the wrong source for a supported café fact. This motivated isolating topics for claim writing and checking verbatim spans.

There was no clean fourth topic with comparable data. After excluding shared URLs and requiring a single matching place in the original five markets, two other archived scans left only five Singapore bubble tea results and zero Claude Code results. A search locale alone does not establish where an example occurs. Generalisation remains unmeasured.


## Decision first, then retrieval

**Test 5** asked Qwen for a decision and two competing descriptions before searching. Each subject contributed a single unranked snippet per market to disambiguate the planning prompt. All 298 links and 152 replies remained eligible for retrieval. The model generating facts saw only one subject at a time.

For each proposed answer, rank passages by multilingual similarity plus 0.3 times the margin against the other answer. Take up to four different markets per answer. Ask Qwen for two passage IDs, quotes, claims and a question. Reject any unsupported source assignment, number or text span. Retrieve a competing thread for each surviving claim, then give Qwen the two shuffled passages per claim in a fresh context. Require a matching source, a continuous supporting span and a useful shared question. A competing thread is a distractor unless it independently confirms the same claim.

The shared planning call took **221.60 s**, including 45.72 s decoding. Further elapsed times below include initial retrieval, drafting, checking and any queue delays. Processes overlapped across experiments. The full sequential test took about **504 s** by summed stage times. Zero of three pairs passed.

| Topic | Initial retrieval | Draft | Second model check | Total after planning | Mechanical outcome |
| --- | ---: | ---: | ---: | ---: | --- |
| Running | 25.975 | 60.44 | Skipped | 86.456 | Apostrophe changed in the Tokyo quote |
| Blind boxes | 2.565 | 92.10 | 32.76 | 128.971 | Wrong or missing support |
| Coworking | 1.865 | 65.07 | Skipped | 66.938 | Space omitted in Japanese transcription |

### Before and after on exactly the same records

These are summaries of **rejected model drafts**, not findings. The Phase 2 manual examples were excluded. Each draft uses two distinct links, one per side. The scores follow the same conventions as test 4.

| Topic and baseline | Test 5 output | D | N | R | Facts | Source audit |
| --- | --- | ---: | ---: | ---: | ---: | --- |
| Running clubs · no action match | “How do I join a running group that fits my schedule?” A [Tokyo reply](https://www.reddit.com/r/tokyo/comments/11b9peo) distinguished trail from city groups. A [Singapore listing](https://singaporeinternationalmarathon.com/train/run-clubs) described weekly volunteer runs. | 1 | 1 | 1 | 2/2 | Both facts were traceable. The first says nothing about times. An apostrophe alone explains the mechanical failure. |
| Blind boxes · no action match | “Where can I buy a random toy collection today?” Qwen paired a [Singapore product](https://kenshop.sg/products/singapore-bus-stop-blind-box-series-1-individual) with a [Japanese retailer expansion](https://adv.tokyo-np.co.jp/prtimes/article97825). | 0 | 0 | 1 | 0/2 | Random packing does not show physical store availability. A planned expansion and existing specialist stores do not establish current stock. Neither supports availability today. |
| Coworking · one affordability match | “Which layout supports focus and connection?” A [Korea discussion](https://www.reddit.com/r/korea/comments/qzt9gn) mentioned private rooms and a tiny lounge. A [Japanese video](https://www.youtube.com/watch?v=_fHrJi0upZ0) described an individual work booth. | 1 | 1 | 1 | 1/2 | A single lounge became plural. The second example says nothing about connection. Neither measures the effect of layout. |

Even when both quoted passages matched exactly, the blind-box paraphrases added availability. Counting matching characters as proof would have given false confidence. The judge also returned a span from the other task for one of those claims. This is why the program checks the span against the assigned passage.


### Two follow-ups to isolate the failures

**Test 5a** changed only quote handling. Map straight and curly apostrophes and an omitted space between adjacent Japanese characters back to a contiguous original span. Retain the original text. Both rejected transcriptions were recoverable. All three pairs reached the verifier, which rated each question unrelated. On running clubs it chose the wrong passage twice, despite both facts being traceable. On coworking it returned neither for both. There were still zero accepted pairs. With the previous drafts cached, the extra wall times were 121.914, 0.066 and 118.417 seconds respectively. New judge calls took 97.04 and 116.50 seconds.

**Test 6** used the same initial Qwen decisions, but retrieved the question directly. The hypothetical answers had drifted away from the question. For example, open membership and nonprofit status say little about timing. Rank each passage by similarity to the question minus 0.55 times similarity to the topic alone. Keep up to eight distinct links, at most two per market. Qwen selects an immutable passage ID and may narrow the question. A separate verifier must still find the supporting span and discriminate the source. The larger pool of practical details costs another model pass per surviving pair.

The diagnostic retrieval pass took 19.13 seconds for three topics. The evaluation reused those vectors and the 221.60-second initial plan. Timings below are incremental and include queueing. All three topics were run with identical rules. The examples are drafts.

| Topic | D | N | R | Facts | Draft and evidence check | Seconds after planning |
| --- | ---: | ---: | ---: | ---: | --- | ---: |
| Running | 1 | 1 | 2 | 1/2 | A [Singapore directory](https://runningcrews.com/run-clubs/singapore) shows schedules by day. Qwen invented an app requirement for [a Seoul club](https://runtalk.kr/crew/226088) whose saved text actually gives a Wednesday meeting time. It also generalized the examples to countries. The verifier returned empty spans. | 100.128 |
| Blind boxes | 0 | 0 | 1 | 2/2 | A [Japanese online shop](https://tokyointerior-onlineshop.com/view/item/000000024788) offers six designs plus a secret. A [Singapore promotion](https://www.instagram.com/reel/DeqnqqDkWPK) lists $12.90 per plush toy box. The facts are supported as listings. The “today” premise is unverified, and assortment versus price still mixes attributes. A copied span failed. | 223.861 |
| Coworking | 2 | 1 | 2 | 0/2 | A [Singapore reply](https://www.reddit.com/r/asksingapore/comments/1tlmzn5) mentions mixers and quieter spots, but the purpose of those spots is cut off. A [Tokyo listing](https://techgym.jp/tokyo/entre-salon-ginza) explicitly separates areas allowing and forbidding calls. Qwen claimed all free desks ban calls and private booths allow them. The verifier selected the wrong source. | 202.933 |


The three test 6 drafts again had **three fully supported claims out of six** under the strict rubric. The count credits the schedule listing against the full saved excerpt, which completes the clipped phrase about meeting points. Each draft cited one distinct link per side. No pair passed and no independent second source confirmed both sides. The planning and evaluation stage times sum to 748.52 seconds, about 12.5 minutes, excluding the diagnostic pass. This is an estimate from a shared local GPU with cached retrieval vectors.

**The closest result to a useful insight** was “Which layout balances focus and connection?” The sources suggest a testable distinction between social events plus quiet spaces in one account and explicit quiet versus conversation zones in one listing. This interpretation is my reading of the retrieved evidence. Qwen's own text contradicted the Japanese listing. It would be misleading to credit the system with the corrected comparison or generalise either example to a country.

### Transfer and a known-answer check

I applied test 6 unchanged to two additional subjects held out from these iterations. These are older Pulse development data. The same planner took 80.78 seconds for both. For **capsule hotels** (135 links, 220.863 seconds after planning), a landside nap recommendation was paired with general hourly pricing. Only one example established airport proximity. For **glamping** (114 links, 195.568 seconds), a villa without resident staff was compared with an operator disputing a mould complaint. The complaint gives no information about on-site staffing. Both were rejected.

The separate judge labelled all eight distinct real pairs it reviewed in tests 5, 5a and 6 including transfer as unrelated. As a positive control I supplied two English claims word-for-word alongside distractors. One shop lends a bicycle during repairs, another mechanic comes to the customer's home. The question explicitly asked about borrowing a bike versus having a repair done at home. The model found both exact passages and still called the question unrelated (88.06 seconds). Reversing the order of the four verdict options gave the identical false rejection (97.30 seconds). This demonstrates a failure of this prompt and local configuration on one simple case. It does not establish an intrinsic limit of Qwen or a general error rate.

## Recommendation

Keep the frozen engine as the unchanged control. Use the decision-based search only as a private source-finding tool. Leave automated publishing and recurring country summaries off. More search integrations cannot repair an invented condition or an unreliable verdict on text already present.

The next useful comparison would independently benchmark short, single-claim checks on a balanced set of supported, contradicted and insufficient passages. Separately assess whether both facts answer the same practical question. Include swapped links, negation, starting prices and incomplete snippets, with original-language review. Measure false rejection as well as false acceptance before relying on an automated judge. Reserve fresh subjects for the end. Repeated independent examples and a second collection period are needed for stronger market-level claims.

## Reproduction

The [run log](reasoning-runs.json) contains the full baseline fingerprints, completed call timings, draft summaries, IDs and rejection reasons. Treat all draft wording as unverified. Original transcripts, excerpts and replies stay in the private cache. The [implementation](../collector/reasoning.py) reads existing research reports and offline Monid data, with no collection calls. It requires the collector environment, the cached multilingual encoder, Ollama on loopback and the installed `qwen3.5:9b` model (local ID prefix `56671c2ab938`). A different model under the same tag requires a fresh response cache.

```sh
shasum -a 256 -c config/phase2/frozen.sha256
.venv-collector/bin/python -m collector.validation all --batch 2026-12-22 --offline
for variant in batch constrained decision typography focused; do
  .venv-collector/bin/python -m collector.reasoning running blindboxes coworking --batch 2026-12-22 --variant "$variant"
done
.venv-collector/bin/python -m collector.reasoning matcha microdramas --batch 2026-12-22 --variant constrained
.venv-collector/bin/python -m collector.reasoning travel --batch 2026-12-22 --variant focused
```

Test 1 was a stopped pilot using `hypotheses` and `retrieve`. Test 2 uses `--variant grounded`. Tests 3a and 3b were offline diagnostics on the failed drafts. The hybrid score adds the cosine similarity of character 3–5-grams with sublinear term frequency on the description plus claim to each parent thread's best dense score. It never replaces the cited source. Test 5 is `decision`, 5a is `typography`, and 6 is `focused`. The two travel subjects are labelled `transfer` in the log.

Running without `--publish` leaves the site untouched. The separate experiment files under `public/data/reasoning/` show the focused run, including abstentions. On the three trial pages the browser hides old results if the report timestamp or cited source changes. The normal worker continues to use Phase 2. A final replay with local generation requests blocked reproduced the focused outputs apart from timing and confirmed equality to the original Phase 2 JSON for all three topics.
