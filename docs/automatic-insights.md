# Automatic market comparisons

The local research worker runs the comparison after each successful free Monid refresh. The page displays automatic leads above the reviewed examples. Each lead has source links, counts, a check for evidence pointing the other way and a check for dependence on one URL. No manual review file is needed. Markets describe where the content is about, not where the authors live.

## Run again without collecting anything

The private Monid cache, matching public report, Python embeddings extra and a locally cached multilingual MiniLM model are required. Qwen 3.5 9B on loopback Ollama proposes a follow-up experiment. Use the second command for the lighter version without Ollama. Each command overwrites the automatic report, leaving the reviewed examples alone.

```sh
.venv-collector/bin/python -m collector.insights all --batch 2026-12-22
.venv-collector/bin/python -m collector.insights all --batch 2026-12-22 --no-writer
```

The local worker reads `public/data/insights/` directly. Rebuild the static site with `npm run build` to include an updated copy elsewhere. The website checks the topic, report timestamp, cited URLs, subjects and indices. The original keyword report remains usable if analysis fails. A successful free research refresh can take several additional minutes while the local models run. There is no cloud fallback.

## Where the interpretation comes from

- The collector joins saved results to the private snippets and sampled replies. Links referring to multiple markets stay outside the comparison. Each reply has its own embedding. A thread gets at most one vote per interpretation.
- The pilot has four predefined decision questions covering visit planning, travel access, value and production. Multilingual embeddings compare passages with ten candidate actions. Each match also needs a supporting text pattern in the original language. The 0.32 cosine cutoff is a heuristic, not a calibrated probability. The same tests apply in all markets. Wording coverage differs by language.
- Pulse ranks pairs on the same subject by support on the thinner side, overlap in source types, total links and semantic similarity. It looks for the opposite framing in both places. When a side depends on one URL it removes that URL and ranks again. Near-identical article openings are collapsed. Different coverage of the same event can still get through.
- The factual reading uses a template filled from matching evidence. Figures reflect the saved text and may be claims by a business. The suggested experiment is generated locally and can introduce hypothetical details. A missing writer leaves the evidence available. No process verifies the present content of external pages.
- `.worldview/semantic/<batch>/<topic>/evidence-audit.json` is private. It records the matched passages by key and comment position, the evidence span and the model score. The public export omits private snippets, raw replies and model drafts.

## What the pilot showed

Across 411 eligible links and 107 replies, four comparisons survived. Each had only one supporting URL on at least one side. Removing that URL erased the microdrama and both travel comparisons. Matcha switched from Singapore pickup versus Japan queues to Japan queues versus Korean reservations. Swapping the market labels in test copies reversed the assignments. These are checks of program behavior on the development sample.

The Tokyo capsule count is four matching replies out of thirteen. An earlier manual reading counted five. The automated test missed one variant of the phrase for a business hotel. All those replies came from one thread.

The optional `--audit-open` diagnostic runs Qwen 3.5 4B on open-ended candidates from clusters and semantic search, then rewrites and checks the pairs in fresh contexts. It requires the smaller model in addition to the regular setup. This experiment rejected all seven pairs on this sample. Examine `open-audit.json` privately. Model self-checks sometimes approved unsupported claims or mixed up sources. No open-ended prose is automatically published.

## Proposed release checks

Start the next phase with fresh evidence and leave the decision rules unchanged for the evaluation. Check whether leads remain interesting across two new batches, whether their cited passages support every detail, and whether one source or platform explains each result. A repeat URL across batches is still one source. Hold broader automation until at least two unrelated links support each side of a recurring comparison and spot checks find no unsupported claims. Keep isolated stories labelled as leads.
