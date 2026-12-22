# Milestone 2 · What recurs within each market?

23 December 2026 · [Experiment results and source links](behaviour-results.json) · [Evidence collection](coverage.md)

**Two leads survived both automatic checks.** One is a request for flexible coworking passes in Singapore. The other is a positive evaluation of internet reliability in Indonesian coworking spaces. Both rely on Reddit alone. No repeated action or workaround passed, and no running-club finding survived both checks. These results do not establish country differences.

## What Pulse found automatically

| Market | Coworking threads / replies | Running threads / replies | Result |
|---|---:|---:|---|
| Singapore | 43 / 7 | 29 / 29 | Two threads ask about pass-based access. No running lead survived both checks. |
| Japan | 30 / 4 | 27 / 18 | Neither topic passed. Running pairs largely repeated city names. |
| South Korea | 34 / 20 | 35 / 0 | Neither topic passed. Two accounts of the same running programme did not establish a distinctive shared practice. |
| Thailand | 24 / 19 | 24 / 32 | Neither topic passed. Early or late access was overstated as needing 24/7 opening. |
| Indonesia | 35 / 11 | 26 / 8 | Two threads report reliable coworking internet. No running lead survived both checks. |

The quotes below are Pulse's generated findings. Context comes from my review of the original saved excerpts.

**Singapore · Coworking · Request**

> Both request coworking spaces in Singapore with pass-based access.

A [team visiting for a week](https://www.reddit.com/r/asksingaporepeople/comments/1u79iuw) sought a day pass. A [night worker](https://www.reddit.com/r/asksingapore/comments/1km8zqq) wanted hourly or daily access as an alternative to booking another room. The latter motive appears in just one thread. Neither establishes a purchase. Both sources were already in the baseline. The isolated check selected a weak first quote about the visit length. The other check located the day-pass clause in the same excerpt.

**Indonesia · Coworking · Evaluation**

> Both users report reliable internet at a coworking space.

A [Canggu discussion](https://www.reddit.com/r/bali/comments/1kyw5j5) highlighted reliability alongside other features. A [Jakarta discussion](https://www.reddit.com/r/indonesia/comments/9vgvu6) reported uninterrupted service. The targeted social expansion added the Jakarta source. The evidence does not show whether connectivity determined a purchase decision.

## Stronger leads for follow-up

These examples came from automatic retrieval. My assessment is separate from the model's retained results. Excerpts are limited to the saved text.

- **Singapore running clubs.** Pulse paired a [report of a pace group growing beyond 20 people](https://www.reddit.com/r/asksingapore/comments/1wbjc75) with a [comment about blocked pavements](https://www.reddit.com/r/asksingapore/comments/1x3apk1). Size alone does not prove obstruction. Local semantic search then ranked a [third discussion about taking multiple lanes or forming a very long single file](https://www.reddit.com/r/asksg/comments/1t61ktr) first. The latter two discussions make crowding on shared routes worth investigating. These are observations about groups, with no evidence of how common this is. All three threads came from expansion.
- **Indonesia coworking.** One [Jakarta request](https://www.reddit.com/r/indonesia/comments/wn6xll) specified at least 10 pm and another [Bali request](https://www.reddit.com/r/bali/comments/1friayd) specified 24-hour access. The isolated check missed the common need for late access. Local search also surfaced [someone who values 24-hour access for midnight calls](https://www.reddit.com/r/bali/comments/1hmumxw). That is one stated reason. It cannot be assigned to the other two people.
- **Thailand coworking.** A [Bangkok question](https://www.reddit.com/r/bangkok/comments/1vcdjmb) asked for early or late opening, and a [Chiang Mai thread](https://www.reddit.com/r/chiangmai/comments/1j2qzsi) discussed round-the-clock access. One check mistook replies describing 24-hour supply for two users requesting it. The other check rejected the match.

## Experiment design

The input is the 22 December expanded sample of 307 deduplicated threads and 148 replies. Each topic and market is processed independently. No prior model labels, manual decisions, example findings, query arm or country tags are given to the model. The excerpts themselves can mention locations. The five markets reflect collection geography, with no verified author residency or identity.

The pilot used GPT-6 Luna with reasoning disabled, redacted excerpts, storage disabled and cached responses. No new Monid searches were run. The model processes the original languages. The automated rules are topic-independent. New heuristics were developed while inspecting these ten samples, so this is a development run.

| Variant | Hypothesis and outcome | Proposed | Retained | API seconds | Estimated USD |
|---|---|---:|---:|---:|---:|
| direct | A single reading could find recurrence. The second citation for a 5 km stopping strategy failed. | 1 | 0 | 16.7 | 0.00409 |
| staged | Short English notes could reveal shared details. Requests and actions were conflated. | 2 | 0 | 46.3 | 0.00626 |
| pairs | Retrieving up to three plausible pairs per market improved recall of candidates, including generic place matches. | 30 | 10 | 67.6 | 0.00929 |
| overlap | Reconstructing a shared detail without the proposed claim produced generic praise and venue features. | 30 | 4 | 67.1 | 0.00871 |
| edit | Rechecking the title and supporting passage against the proposed claim recovered explicit constraints but still overclaimed. | 30 | 8 | 86.2 | 0.01044 |
| confirm | Searching related discussions in the same channel could replace weak evidence. One output confused supply and demand. | 30 | 3 | 96.8 | 0.01129 |
| isolate | Reading the two passages separately could prevent cross-thread confusion. It still accepted a generic city search. | 30 | 4 | 100.2 | 0.01111 |
| agreement | Keep the same source pair and kind only when both checks retain it. More conservative, with some clear misses. | 30 | 2 | 110.9 | 0.01196 |

The last two model checks branch from the same eight edited candidates. Agreement tests the two URLs and the kind of evidence. It does not establish identical wording or entailment. Both checks use the same model. Grounding requires verbatim spans from two distinct threads and rejects duplicated quotes. A thread with many replies still counts once. The results keep single-channel leads separate from those spanning channels. Distinct URLs cannot guarantee independent authors.

The extra local search used the installed multilingual MiniLM encoder to rank passages for each of the eight edited candidates. It excluded their two seed URLs, retained at most three new threads each, and made no model requests. Similarity measures relevance only. Results stay separate from automatic acceptance.

The experiment used **85 distinct API calls**, 119,443 input tokens and 8,680 output tokens across all variants. Shared calls were reused. Total recorded API time was 160.4 seconds and cumulative estimated usage cost was **US$0.01857** under the existing Luna benchmark rates. Each row shows the cost and latency of that variant including shared steps. Do not add the rows. Cached replay has no additional API charge.

## Recommendation

Keep this as a research tool. Before cross-country comparison, test retrieval **before** the final evidence checks. A better question is whether another source directly reports the same specific issue. The Singapore example shows how a plausible initial pair can crowd out stronger evidence. Evaluate on held-out topics with independently labelled positives and negatives. Measure missed patterns as well as false positives. The current pilot does not measure recall or prove that expansion improved insight quality.

## Replay

The [collector](../collector/behaviours.py) is separate from the regular refresh and UI. With the private coverage sample and response caches available, run from the repository root.

```sh
.venv-collector/bin/python -m collector.behaviours
```

The default command prints surviving findings and links, and writes the detailed local record under `.worldview/behaviours/agreement.json`. It stops on missing responses. Only explicit `--live` enables billable inference. An estimated US$0.02 limit applies cumulatively across the behaviour cache. Common contact fields and URLs are masked in model inputs. Raw excerpts and generated evidence records stay in the private cache.

For the full comparison, run all variants against the same sample. The optional search requires the locally installed multilingual MiniLM weights.

```sh
for variant in direct staged pairs overlap edit confirm isolate agreement; do
  .venv-collector/bin/python -m collector.behaviours --variant "$variant"
done
.venv-collector/bin/python -m collector.behaviour_audit --search
.venv-collector/bin/python -m pytest -q tests/python
```

The audit checks sample fingerprints across variants and writes `.worldview/behaviours/summary.json`. The linked JSON is the shareable snapshot. It includes the two leads and the exploratory nearest matches. Entries in `exploratorySearch` include rejected drafts and unrelated matches and must not be treated as accepted findings.
