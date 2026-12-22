# Pulse · Evidence retrieval before verification

23 December 2026 · [Machine results and diagnostic claims](behaviour-retrieval-results.json) · [Earlier pilot](behaviours.md)

**Recommendation.** Use semantic retrieval before source-by-source verification. Permit one competing hypothesis for rejected leads, then stop. The pilot produced four candidates for review, up from two. Only one candidate used a newly retrieved supporting source. One came from revising the claim against the original pair. All four are single-channel leads. No action, workaround or difference between countries was established.

## Evidence review

| Sample | Earlier result | New result | Assessment of saved excerpts |
|---|---|---|---|
| Singapore coworking | Pass-based access | Same two sources | A [visiting team](https://www.reddit.com/r/asksingaporepeople/comments/1u79iuw) and a [night worker](https://www.reddit.com/r/asksingapore/comments/1km8zqq) sought day or short passes. No evidence of purchase. |
| Indonesia coworking | Internet reliability | Same two sources | [Canggu](https://www.reddit.com/r/bali/comments/1kyw5j5) and [Jakarta](https://www.reddit.com/r/indonesia/comments/9vgvu6) reports mention reliable service. The evidence supports customer evaluations. The buying decision remains unknown. |
| Singapore running clubs | No result | Crowding on shared routes | A [group-size account](https://www.reddit.com/r/asksingapore/comments/1wbjc75) was insufficient. Semantic search found [multiple lanes occupied](https://www.reddit.com/r/asksg/comments/1t61ktr), which paired with [blocked pavements](https://www.reddit.com/r/asksingapore/comments/1x3apk1). The generated claim “Run-club groups block footpaths” is too categorical. Only one excerpt specifies a pavement. A defensible description is that two posters described large groups taking up space on shared routes. |
| Indonesia coworking | No result | A request for access outside daytime hours | One [Jakarta question](https://www.reddit.com/r/indonesia/comments/wn6xll) requires access until at least 10 pm. A [Bali question](https://www.reddit.com/r/bali/comments/1friayd) specifies 24 hours. The revised hypothesis covers both without attributing the same motive or requiring round-the-clock access in both. |

The other seven topic–market pairs produced no accepted leads. That includes all Japanese, South Korean and Thai samples and Indonesian running clubs. Five pairs had no surviving proposal at the input to this experiment. An empty cell is inconclusive. These are assistant assessments based on cached snippets and replies. Distinct URLs do not guarantee distinct authors.

## Controlled comparison

The [protocol](../config/coverage/retrieval-protocol.json) records the starting fingerprint, review criteria and eight known leads. The initial 30 candidate pairs and eight shortlisted leads came from the same 307 threads and 148 replies. No new collection or prior manual labels entered inference. The same Luna model ran with reasoning disabled. Search used the installed multilingual MiniLM encoder, restricted to the current topic and market. Each thread contributed at most one new passage. Seed URLs were excluded. Rankings are candidate evidence only.

| Variant | What changed | Leads | Calls | API seconds | Estimated USD |
|---|---|---:|---:|---:|---:|
| baseline | Original agreement on thread pair and kind | 2 | 53 | 110.9 | 0.01196 |
| retrieval | Same checks, seeds plus top three neighbours per lead pooled in each market | 0 | 53 | 113.2 | 0.01187 |
| additive | Also retain all earlier same-channel context | 0 | 53 | 114.3 | 0.01211 |
| seeds | Separate source decisions, original two sources, quote-only pair check | 0 | 58 | 121.4 | 0.01154 |
| independent | Same check plus top three per lead | 1 | 83 | 161.8 | 0.01321 |
| context-seeds | Separate decisions and a full-passage pair check, original sources | 2 | 58 | 120.5 | 0.01162 |
| context | Same full-passage checks plus semantic retrieval | 3 | 83 | 163.5 | 0.01333 |
| bounded | Let Luna choose one retry or stop | 3 | 88 | 172.0 | 0.01374 |
| challenge | Require one alternative for each rejected lead | 4 | 124 | 232.3 | 0.01639 |
| checked | Rewrite the four leads and check again | 3 | 132 | 243.4 | 0.01684 |

Each row counts the complete logical pipeline including reused calls. API seconds sum recorded call durations, excluding local embedding time. They are single-run estimates. The first revision search took about 18 seconds with local embedding work, and a cached search replay took under one second. Across the entire comparison including controls, **139 new calls cost an estimated US$0.01059** using Pulse's existing Luna rate calculation. Shared responses were reused. This is a usage estimate, not a billing statement.

### Why the changes mattered

1. **More context alone failed.** The original batched judge labelled the same pass and connectivity evidence weak after inserting neighbours. This happened even when preserving its prior context. The old isolated check also cannot agree on a replacement URL. The revised design checks every passage independently for role, literal support and an exact quote.
2. **A quote can omit who is speaking.** The fragment “offer hourly/daily passes” looked like a seller statement without the preceding request. Restoring the two passages recovered the two baseline leads. Adding retrieval under otherwise identical checks surfaced the crowding lead. A check still sees at most one pair, chosen in seed-first order. A stronger pair could be missed.
3. **One competing explanation helped.** This is a bounded tool loop with structured decisions. The model receives evidence and failed checks, proposes an alternative and an opposing search, and receives up to three matched sources plus two additional possible counterexamples. Pulse rechecks the two original sources and these neighbours under the same rules. The role is fixed, at least one original thread must remain, and the loop cannot repeat. The optional policy stopped on all five failures. The required variant tested five alternatives, four failed, and one passed. No same-role direct counterexample was detected. Opposing search hits often concerned supply instead of demand, so this gives little evidence of uniqueness.
4. **Rewriting weakened specificity.** The extra writing pass reduced the after-hours result to “Both reports ask about coworking spaces.” The pair judge marked this specific and rejected a valid internet paraphrase. The default pilot keeps source-linked research leads and omits this rewriting pass.

## Verification bar

Use a different standard for each output. These are recommended review criteria. The current code automates only the research-lead checks.

- **Research lead.** Require two distinct deduplicated threads with anchored quotes, the same speaker role and the same practical detail. Each must support the complete claim independently. A question can establish a constraint someone sought. Actions require reported behaviour. Label mixed or opposing evidence and keep channel limits visible. The code checks matching and model verdicts. It cannot establish author identity or guarantee that the wording is precise.
- **Recurring behaviour ready to show.** Require independent sources, a second channel or independent corroboration, and review of exceptions. The claim must still say something useful after removing the topic, brand and place. Reject implied motives, features offered by sellers in place of user demand, and details borrowed from a single thread. Keep a rejected or ambiguous result out of automatic publication.
- **Country comparison.** Require the same standard in both markets, a comparable underlying need, and explicit searches for the supposed contrast in both directions. A missing result does not establish absence. Keep causal explanations separate as hypotheses.

The [12 diagnostic statements](../config/coverage/verification-controls.json) were written after observing the pilot, then tested against fixed pairs. The source and context checks accepted 3/4 positive cases and rejected 7/8 negative cases. A paraphrase about connectivity failed. A generic topic statement passed. These are development checks, not an independent accuracy estimate. Verify on unseen topics before automatic publication.

## Replay

From the repository root with the private caches, collector environment and local MiniLM weights, run the recommended path with `.venv-collector/bin/python -m collector.behaviour_retrieval`. Use `--variant context` for the faster single pass. The previous `collector.behaviours` entry point and the website remain unchanged.

```sh
set -e
for variant in baseline retrieval additive seeds independent context-seeds context bounded challenge checked; do
  .venv-collector/bin/python -m collector.behaviour_retrieval --variant "$variant"
done
.venv-collector/bin/python -m collector.behaviour_controls
.venv-collector/bin/python -m collector.behaviour_comparison
.venv-collector/bin/python -m pytest -q tests/python
```

Only explicit `--live` permits paid cache misses. The experiment and controls share a cumulative US$0.02 estimated budget in their own cache. The earlier pilot cache is read-only during reuse. Results and raw evidence stay under `.worldview/behaviours/retrieval/`. The comparison checks all evidence fingerprints, starting leads and baseline output before exporting a summary without raw snippets.
