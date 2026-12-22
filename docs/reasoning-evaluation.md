# Reasoning-first evaluation protocol

The unit of evaluation is one **specific comparison** between two cited examples. A valid pair is a lead. A claim about a country requires stronger supporting evidence. No individual post, advertisement or group of replies from a single thread can establish prevalence.

Use the December 22 cached reports for running clubs, blind boxes and coworking spaces. Join source snippets and replies with the same exclusions as phase 2. The original reports remain the baseline. No collection calls, market-specific instructions, hand-labelled actions, prior reviewed comparisons or topic examples enter the prompts.

## Outcomes

Evaluate each proposed pair directly against the original-language excerpts. Report the following separately, without combining them into an overall score.

- **Depth** is 0 for a label, 1 for a concrete difference and 2 for a practical decision that follows from the contrast.
- **Novelty** is 0 for a restatement of the topic, 1 for a specific distinction and 2 for a non-obvious relationship or workaround. This is an editorial assessment, not novelty against all published research.
- **Relevance** is 0 for unrelated claims, 1 for two examples on the same topic and 2 for comparable examples addressing a common question.
- **Factual accuracy** counts fully supported claims out of the two proposed facts. Check scope, conditions, quantities, actor and whether a statement is only an offer. Check the question separately for unsupported premises.
- **Evidence coverage** reports the fraction of topics with at least one usable pair, number of distinct supporting links per side, and whether retrieved alternatives confirm or challenge the reading. Similarity does not count as corroboration.
- **Hallucinations** count unsupported additions, contradictions and wrong citations, including in rejected drafts. A method that abstains gets no accuracy or quality score.

Do not claim statistical significance from three topics. This is a retrospective comparison with a known failure set. Earlier manual spot checks are never credited to the automatic system. Reusing development topics only checks transfer. It cannot serve as a fresh blind benchmark.

## Experiments

1. **Frozen baseline.** Recompute both depths of the original comparison, check hashes and require equality to the published JSON.
2. **Name only.** Generate hypothetical search sentences before retrieval. Test whether the model resolves the topic correctly without seeing any data. Stop a branch when the plan changes subject.
3. **Sample and abstain.** Show Qwen the first three passages per market, cycling through sources. No keyword gate. Allow an empty list. Search the complete corpus for evidence after planning.
4. **Separate proposing from rejection.** Present two passages per market. Request one tentative pair per subject. The full collection is searched afterward for candidate evidence for each claim. Reject invalid references, mixed subjects, same market, repeated text, and new numbers. Require both original passages to outrank the swapped pairing by multilingual embedding similarity. Ask a separate Qwen call to match each claim to either shuffled source or neither. This checks attribution without exposing the planner’s IDs or its question. The judge is the same model and can share its errors.

All latency figures include queue time unless labelled otherwise. Cached repeats measure replay speed only. Model call metadata is recorded privately under `.worldview/reasoning/calls/`, keyed by the entire payload. The generation endpoint is fixed to loopback. The optional export contains only links, generated paraphrases and questions.
