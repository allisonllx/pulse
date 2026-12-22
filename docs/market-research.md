# Market research

See the [phase 2 results and replay instructions](phase2.md) for running clubs, blind boxes and coworking spaces. These topics use ten attempted comment threads and retain the original three-thread sample for comparison.

The worker now produces [automatic comparisons](automatic-insights.md) after a successful refresh. The separately reviewed examples below remain available for comparison with the original batch.

Open [/research/](http://127.0.0.1:8787/research/) on the local worker, or choose **Compare markets** in Explore. The static build reads the same three reports without an API key. The older geographic keyword scan service remains separate and still needs its own proxy configuration.

## Run locally

Use the Python environment from the README. For this feature the base collector dependencies are sufficient. Put `MONID_API_KEY` in the environment or the ignored `.env.local` file at the project root. Keep the key on the server.

```sh
npm run build
npm run scan:serve
```

**Run today’s free research** queues one of the three topics. The worker accepts requests on loopback, runs one scan at a time, and reuses successful requests for the Singapore calendar day. Reloading a page does not cancel a job. A completed refresh is saved under `public/data/research/`. Rebuild before serving a fresh static export elsewhere.

The same engine is available on the command line.

```sh
.venv-collector/bin/python -m collector.research all
.venv-collector/bin/python -m collector.research travel --markets JP SG --output artifacts/market-subset
.venv-collector/bin/python -m collector.research matcha --batch 2026-12-22 --offline --output artifacts/replay
```

Use a different output directory for experiments. The default overwrites the corresponding local report on success. A Git clone contains the public reports. Replaying a batch needs the private cache under `.worldview/monid/YYYY-MM-DD/` on the collection machine.

## Coverage and cost

- Each subject uses one common English search, one local web query and four site-specific searches per country via Monid TinyFish `/free/search`. The travel report treats capsule hotels and glamping separately. This totals 120 search requests for all three topics before cache hits.
- The default also attempts up to three comment threads per topic on Monid's free social endpoints, rotating markets and sources to spread the sample. Use `--comments 0` to skip them or increase the cap to 20 per topic. A missing or empty thread supplies no evidence.
- Optional `--native` replaces indexed Reddit, YouTube and TikTok searches with Monid free social searches. Instagram discovery remains indexed. Running all markets and subjects in this mode requires up to 60 social searches before comments and can exceed the shared hourly quota. Try one topic first.
- Only allowlisted endpoints tagged free with a confirmed zero USD per-call price can execute. The worker checks reported cost, stops on unexpected pricing and skips a rate-limited provider for the rest of the run. No paid fallback. Retry the same batch after quota resets to fill missing searches. Incomplete discovery preserves the previous report. Missing comments are marked separately.
- Raw responses and comment text stay in the ignored cache. The public report includes titles, source URLs, query settings, timestamps, theme matches and aggregate comment counts.

## Interpreting a comparison

The English searches measure URL overlap under different country settings. Local searches use curated phrases and city anchors for web and video, plus country names for Reddit. This changes both the query and the sample. Do not interpret differences as a causal country effect.

Evidence needs a topic match and a place mention or a recognized local subreddit. A reference to a place may describe a destination or ingredient origin. It does not establish the author's residence. Multiple-place results remain visible but do not enter theme comparisons. URLs are deduplicated within each market. Different URLs can still cover the same product or campaign.

The first examples pair matched headlines across markets. Theme buttons show counts of matching links and examples of matched words with short English glosses where available. Click a theme to inspect the linked evidence. The rules in `collector/research_evidence.py` use multilingual patterns and can miss synonyms or context. Topics and query variants live in `collector/research_queries.py`. The date shown is collection time. Results can include older material and should not be read as a trend over time.

Comment counts use case-folded distinct text within each thread. Categories can overlap. The sample is bounded and selected from available links, so these counts cannot estimate public sentiment or national preferences.


## Offline semantic comparison

The research page shows the original question, two reviewed comparisons per topic, links to supporting and conflicting evidence, and the unedited result list for each semantic search. Expand the grouping check to see what emerged before specifying a question.

Replay uses the saved keyword report and private Monid batch. It makes no Monid requests. The collector needs the Python `embeddings` extra and a local copy of `sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2`. Drafting uses the local Ollama model `qwen3.5:4b` at 127.0.0.1. Missing models are never fetched automatically.

```sh
.venv-collector/bin/python -m collector.semantic all --batch 2026-12-22
.venv-collector/bin/python -m collector.semantic all --batch 2026-12-22 --skip-drafts --publish
npm run build
```

1. The first command writes private files under `.worldview/semantic/<batch>/<topic>/`. Inspect `input.json`, `clusters.json`, `retrieved.json` and `drafts.json`. Never publish these files. Use `--skip-drafts` to bypass Ollama. The website needs neither model.
2. Place names are masked before embedding each snippet and each reply separately. Within a subject, the cluster pass collapses near-duplicate passages at 0.87 cosine similarity and excludes duplicate families spanning markets. It groups the rest by average linkage at 0.54. The stability value is the lower of the best Jaccard overlaps at 0.47 and 0.61. Ranking also considers distinct links, source types and missing keyword labels. A stable group may still link unrelated uses of a word.
3. A separate question search includes outliers, retains the closest passage per link and returns up to four links per market. The local model sees only short extracts and may return no drafts. Treat drafts as ideas to check. The questions in `collector/semantic.py` were developed while inspecting this batch.
4. The second command exports only the checked comparisons and public source references under `public/data/semantic/`. For another batch, inspect the new evidence and write a matching file in `config/semantic-review/`. Use the input digest printed by the command. Keys combine a market code and zero-based item position, with one-based comment positions. Each thread counts once. The export rejects changed samples. A new research scan does not run the private analysis or reuse reviews with mismatched timestamps or URLs. Rebuild the static export to update the page.

### What changed on the December 22 sample

| Topic | Single-market links | Without keyword themes | Automatic groups | Supporting links in reviewed cases | Found by question search | Without keyword themes among supporting links |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Matcha | 109 | 80 | 19 | 4 | 2 | 4 |
| Microdramas | 53 | 20 | 11 | 6 | 3 | 2 |
| Travel | 249 | 180 | 44 | 8 | 4 | 6 |

These are distinct links within each topic, excluding counterexamples from the last three columns. Of 18 supporting links, nine appeared in automatic question searches. Five of those nine lacked any original keyword theme. An untagged link was still available by browsing the full keyword report. These counts describe the selected cases and do not measure accuracy or a gain in user interest.

The local writer produced three tentative contrasts across four questions. The matcha draft misidentified a Reddit reply as a curated list. The capsule hotel draft inferred solo and group travel without evidence. The glamping draft inferred preferences from access instructions. The microdrama question yielded no draft. The six published readings were written separately after checking the stored evidence. The original links let readers check the context, which can change after collection.
