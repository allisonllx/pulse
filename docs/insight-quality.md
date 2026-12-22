# Pulse · Insight quality on four held-out topics

23 December 2026 · [Four-topic results](quality-results.json) · [Separate reference scores](quality-reference.json) · [Previous retrieval experiment](behaviour-retrieval.md)

**No finding reached the editorial shortlist.** Only one of 56 proposed pairs made it through evidence verification. The quality screen correctly flagged its limited usefulness, but one example cannot establish whether the screen reliably selects strong insights.

## What was fixed before the run

The [checksum manifest](../config/coverage/quality.sha256) covers the expanded sample, retrieval configuration, scoring code, model settings and core analysis modules. The four topics were held out of the earlier within-market development experiment. They were previously collected and reviewed during the coverage audit. The [pipeline](../collector/behaviour_retrieval.py) used the existing challenge variant, including top-three local retrieval, one alternative for a rejected lead, a counterexample search and the existing context checks. No discovery prompt, retrieval depth, evidence rule or retry limit was tuned for these topics. Earlier manual judgments were excluded.

The new [editorial check](../collector/insight_quality.py) runs after verification. GPT-6 Luna receives the topic, claim, role, two checked excerpts, channel count and count of opposing reports. It cannot modify a claim or restore one that failed a prior check. The editorial judgment is a separate call to the same model, so its errors can correlate with those of the verifier.

| Dimension | 0 | 1 | 2 |
|---|---|---|---|
| Novelty relative to topic | Obvious or generic | Additional detail | Surprising tension or workaround |
| Specificity | Vague | Concrete attribute | Precise condition, action or trade-off |
| Behavioural depth | Description or praise | Customer problem or criterion | Choice or adaptation tied to an obstacle |
| Explanatory value | No practical context | A consequence worth investigating | Repeated explicit connection between trigger and response |
| Evidence strength | Unsupported or wrong speaker role | Direct accounts with limitations | Clear corroboration across channels |

I selected the following thresholds before inference. A lead needs 7/10, specificity of 2, nonzero scores on every other dimension and no identified opposing report to be shortlisted for review. Single-channel evidence is capped at 1/2. Missing support produces a disputed result. Other nonqualifying leads go to background. The score measures a candidate's editorial potential. No tier authorizes automatic publication.

## Results

| Topic | Threads | Replies | Proposed pairs | Sent to retrieval | Alternative claims tested | Passed evidence checks | Shortlisted |
|---|---:|---:|---:|---:|---:|---:|---:|
| Blind boxes | 124 | 69 | 14 | 3 | 2 | 1 | 0 |
| Pet boarding | 78 | 51 | 15 | 1 | 1 | 0 | 0 |
| Secondhand furniture | 64 | 81 | 15 | 2 | 2 | 0 | 0 |
| Wedding dress rental | 112 | 88 | 12 | 0 | 0 | 0 | 0 |
| **Total** | **378** | **289** | **56** | **6** | **5** | **1** | **0** |

The earlier two-topic pilot sent 8 of 30 proposals to retrieval and retained 4 leads before editorial scoring. Here 50 of 56 dropped out before retrieval and all five alternative hypotheses failed. Fourteen of 20 market–topic pairs had no candidate left to search for. Differences in sources, topics and sample sizes limit direct comparison. No measured recall or claim about national behaviour follows from these counts.

### What Pulse surfaced and rejected

- **Blind boxes in Indonesia.** The one verified candidate was “Customers describe a blind-box item as cute.” The editorial call scored it 0/10 and disputed the evidence. The [Threads excerpt](https://www.threads.com/@marypikah/video/DhMuoEHD4hJ/video-pov-unboxing-blind-box-from-miniso-jakarta-miniso-jakarta-travel-toystory) loses product context when clipped. The [TikTok excerpt](https://www.tiktok.com/@kadangjalankadangjajan/video/7565886788640754964) explicitly mentions a blind box. Even if both reactions were grounded, the claim explains little about a decision or trade-off.
- **Pet boarding in Singapore.** A [first-person account](https://www.reddit.com/r/singapore/comments/1612k4m) and a [third-party account](https://bestsingaporeservices.com/pet-boarding) described different problems. The latter did not provide another direct customer account. These are unverified reports.
- **Secondhand furniture in Japan.** Pulse proposed that both customers acquired furniture secondhand. The first excerpt established [visiting many shops](https://www.reddit.com/r/japanlife/comments/1w578vv). The second described [obtaining furniture](https://www.reddit.com/r/japanlife/comments/2ju2wz). Visiting stores alone does not establish a purchase.
- **Wedding dress rental.** Twelve proposed pairs included price questions and rental versus purchase comparisons. No pair survived the preliminary checks. The editorial model received no wedding-related candidate. An empty result gives no estimate of how many good leads the discovery stage missed.

## Separate diagnostic on the four earlier leads

I ran the identical frozen scorer on the four earlier accepted pairs to see how it handles more specific claims. These scores do not contribute to the four-topic comparison.

| Previous lead | Score | Editorial decision |
|---|---:|---|
| Singapore coworking pass requests | 3/10 | Disputed |
| Indonesia after-hours access requests | 5/10 | Disputed |
| Indonesia connectivity evaluations | 2/10 | Disputed |
| Singapore running groups occupying shared routes | 4/10 | Background |

The two request judgments reveal a concrete error. Luna demanded evidence of use or purchase although those claims described what customers sought. The connectivity result also illustrates how excerpts can lose context. Keep these decisions available for review. The sample is too small to calibrate a threshold, and this experiment demonstrated no positive real-world shortlist case.

## Decision

Keep the scores in the research workflow. Before using them to hide findings in the website, benchmark the editor on independently labelled examples spanning requests, actions, evaluations and observations. First investigate the 50 pairs excluded before retrieval. Compare searching for more evidence at proposal time with the current requirement for two plausible supporting threads before search. Preserve this frozen run as a comparison.

## Costs and replay

The main trial made 147 Luna requests, including one editorial call. It used 122,977 input and 13,525 output tokens, with 214.285 summed API seconds across concurrently run topics. Its estimated cost was US$0.02066. Four reference calls added US$0.00036 and 5.171 API seconds. The combined estimate is US$0.02101 using unrounded values and Pulse's existing Luna rates. No data was recollected. Recorded API time excludes local embedding work and differs from wall time.

Run from the repository root with the matching private sample, local multilingual MiniLM weights and response caches. The reference check additionally requires the earlier challenge output.

```sh
set -e
shasum -a 256 -c config/coverage/quality.sha256
for topic in blindboxes boarding furniture bridal; do
  .venv-collector/bin/python -m collector.insight_quality "$topic"
done
.venv-collector/bin/python -m collector.quality_report
.venv-collector/bin/python -m collector.quality_reference
.venv-collector/bin/python -m pytest -q tests/python
```

Replay is offline by default. Explicit `--live` permits billable Luna cache misses with an estimated US$0.02 limit per topic cache. The reference check has a separate cache. Excerpts remain under `.worldview/behaviours/quality/`. The shared JSON files contain scores, source links, model notes and aggregate usage. The web UI and existing research refresh were left unchanged.
