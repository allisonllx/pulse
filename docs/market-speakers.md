# Speaker separation on six topics

**Speaker separation improved attribution in specific examples. The strongest insights did not get more surprising.** The separated run produced 19 exploratory comparisons, one more than the [saved native run](market-native.md) and the same number as a retry using the original text. Luna flagged fewer for review. None reached the standout threshold or found additional support on both sides.

[Compare all three sets, individual assessments and source links](market-speaker-results.json) · [Source boundaries](../collector/speaker_evidence.py) · [Paired verification](../collector/market_speakers.py)

## Matched test

Pulse reused the existing 685 threads and 437 replies from five markets. The existing run comprised 15 Milestone 3 leads plus three native function-calling additions. I froze the eligible source pairs proposed across those stages, including rejections. No searches for new pairs or external collection took place. This measures what verification can recover from existing proposals. It does not measure how speaker-aware search would change Luna's tool choices.

For 670 of the 685 parent passages, a cached search title matched the same canonical URL and an unambiguous exact prefix in the stored text. Pulse now separates that title from its excerpt and splits explicit rendered comment headers. Each saved reply stays separate. The remaining 15 parents lack a reliable title boundary. No author IDs or additional post text are imported. The 1,122 passages become 1,807 units. Multiple units from one URL still count as one thread. A boundary prevents evidence from leaking between text spans. It cannot establish authorship within a snippet.

The benchmark collapsed repeated attempts on the same passage pair, retaining an accepted attempt first. Of 69 distinct eligible passage pairs, 60 had a boundary on at least one side. For these pairs Luna reconstructed a narrow question and two factual claims twice, once with merged input and once with separated units. The separated arm required one unit per claim. The same literal quote checks, role and practical fit checks, two-way counter searches and interest rubric applied in both arms. The nine unaffected decisions, including four accepted leads, carried forward unchanged. Results count a pair of URLs once.

| Topic | Current native | Merged retry | Separated retry |
|---|---:|---:|---:|
| Coworking | 5 | 6 | 8 |
| Running clubs | 3 | 4 | 2 |
| Blind boxes | 0 | 0 | 0 |
| Pet boarding | 0 | 1 | 1 |
| Secondhand furniture | 6 | 3 | 4 |
| Wedding dress rental | 4 | 5 | 4 |
| **Total** | **18** | **19** | **19** |

| Luna assessment | Current native | Merged retry | Separated retry |
|---|---:|---:|---:|
| Standout | 0 | 1 | 0 |
| Useful | 14 | 9 | 15 |
| Ordinary | 1 | 1 | 2 |
| Flagged for review | 3 | 8 | 2 |
| Best score outside review | 5/8 | 7/8 | 5/8 |
| Maximum novelty score of 2/2 | 0 | 0 | 0 |
| Extra supporting threads on both sides | 0 | 0 | 0 |

Compared with the saved 18, separation retained 13, dropped five and recovered six. Four recoveries also passed the merged retry. Only two previously rejected comparisons passed exclusively with separation. Both were coworking examples. Another three existing leads survived separation but failed the merged retry. Luna also scores the evidence it generated. Its review flags are a screening signal, not independent accuracy measurements.

## What changed in the evidence

### Two unique recoveries

- **Paying for an hour of work.** A [Singapore reviewer](https://workin.space/en/singapore/singapore/spaces-singapore-spaces-clarke-quay) found the hourly price high for a single room booking. A [Tokyo commenter](https://www.reddit.com/r/digitalnomad/comments/1wu1uca) described working at a café without a membership by buying a drink. This suggests asking when customers need privacy enough to pay for a room. The accounts do not show anyone switching between the two, or that a café offers comparable privacy. Luna scored this 4/8.
- **Temporary desks.** A [Singapore question](https://www.reddit.com/r/asksingaporepeople/comments/1u79iuw) asks about space for a small team visiting for a week. A [Tokyo reviewer](https://koesiru.jp/ranking/56) used coworking on a business trip when headquarters ran out of seats. Both concern short visits, though only the first concerns a team. The Tokyo reviewer already features in the original set. Luna scored this 4/8. The follow-up title diagnostic disputed the fit.

### Corrections and losses

- **Coworking access.** The original summary of a [Jakarta thread](https://www.reddit.com/r/indonesia/comments/wn6xll) attributed a request for late access and a description of an employer's rented unit to one speaker. The separated comparison with [Chiang Mai advice](https://www.reddit.com/r/chiangmai/comments/1j2qzsi) uses only the question. A different comparison uses the office excerpt separately. The excerpts cannot establish whether the speakers are different people.
- **Wedding dress fittings.** A [Singapore title](https://www.reddit.com/r/asksingapore/comments/1lmjd64) asks where fittings are free. The following text describes a fee credited toward a gown. The revised lead pairs only the request with a [Thai shopper's account of limited try-ons](https://www.youtube.com/watch?v=6-WOTL1ADXE). The merged retry also recovered this pair.
- **Pet boarding.** A [Singapore post excerpt](https://www.reddit.com/r/singapore/comments/1612k4m) reports a bad experience after boarding, while a [Bangkok reply](https://www.reddit.com/r/bangkok/comments/1um1xiy) recommends a sitter. Separation keeps the news headline apart from the personal report. Both retries found the link, but the merged assessment flagged it for review. The report is unverified, and the comparison cannot establish causality.
- **Loss of context.** The separated run dropped the [Seoul storage account](https://kimsgotmoney.com/101) paired with a [Thai storage question](https://www.tiktok.com/@bom_ber_boy/video/7553244725474708743). The merged retry kept it but flagged its scope. A title can help identify the setting even when the title cannot support a claim. Separation also dropped a furniture comparison that had treated a family workshop description as consumer evidence.
- **A questionable standout.** The merged retry gave 7/8 to [daytime setup advice in Chiang Mai](https://www.reddit.com/r/chiangmai/comments/1j2qzsi) versus [a Seoul comment about renting an office](https://www.reddit.com/r/seoul/comments/1lkg3ds). Separation scored it 5/8. The latter speaker speculates about duration. I would withhold any claim about membership rules. This illustrates the instability of model scores.

### Why blind boxes still failed

A [Singapore-linked comment](https://www.tiktok.com/@manganimist/video/7718931102383082783) describes feeling packs to find a desired character. A [Tokyo title](https://www.reddit.com/r/japantraveltips/comments/1rihma7) asks where to buy opened boxes. The main verifier rejected the isolated title for failing to answer the question.

In a separate diagnostic, I supplied the channel and unit type and explicitly distinguished identifying a request from checking whether it addressed the same decision. I applied this to all 13 title-containing proposals that passed the first verification. Two passed compared with four previously. Luna now recognised the Tokyo request but still found the connection weak. The title does not establish why the shopper wants opened boxes. A question about avoiding randomness remains a worthwhile hypothesis. It is excluded from the 19 leads.

## Recommendation

Keep exact speaker boundaries for evidence quotes. Give the verifier a separate context-only field for the topic or setting and test whether this restores useful context without allowing ownership of another speaker's statement. Evaluate against independently annotated speaker roles before changing default behaviour. The diagnostic is separate from the main result. This is a development set of familiar topics.

## Cost and replay

The paired run used 384 new Luna requests, an estimated $0.042752 and 683.3 summed API seconds. The title diagnostic added 17 requests, $0.002234 and 28.5 seconds. Total estimated spend was **$0.044986**. Topics ran concurrently. Summed API time excludes local embeddings and differs from wall time. Prices use Pulse's existing estimates. No new Monid requests were made.

Run these commands with the saved reports, private Monid caches, expanded sample, prior native traces, local MiniLM weights and speaker response cache available.

```sh
.venv-collector/bin/python -m collector.market_speakers
.venv-collector/bin/python -m collector.market_speaker_titles
.venv-collector/bin/python -m collector.market_speaker_report
.venv-collector/bin/python -m pytest -q tests/python
```

Inference is cache-only unless the first two commands receive `--live`. Both share the same estimated $0.02 cumulative cap per topic. Raw evidence and verification quotes stay in the private workspace. The report includes summaries, original links, source positions and segment offsets in redacted strings. The previous discovery path and website are unchanged.
