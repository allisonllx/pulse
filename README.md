# Pulse

**The internet, from everywhere.**

Explore public internet surfaces across countries through cozy 3D cities, geographic keyword scans, and weekly briefings. Topics become storefronts; sampled result appearances become visitors.

## Current status

**Market research** at [`/research/`](http://127.0.0.1:8787/research/) compares six topics across Singapore, Japan, South Korea, Thailand and Indonesia. Saved reports work offline. The local worker can refresh these topics using only free Monid endpoints. See [the research guide](docs/market-research.md) and the [phase 2 test on running clubs, blind boxes and coworking spaces](docs/phase2.md).

The [local Qwen reasoning experiment](docs/reasoning-results.md) replays saved Pulse evidence. It runs separately from routine refreshes. See the [evaluation protocol](docs/reasoning-evaluation.md) for the comparison criteria.

The [independent verifier benchmark](docs/verifier-evaluation.md) separates factual support, comparability and editorial interest. It includes commands to replay the three original drafts and compare with hand-reviewed examples.

The [Gemma and Qwen comparison](docs/gemma-comparison.md) covers matched verification requests and a separate run in which Gemma chooses its own evidence. Qwen remains the default.

The [GPT-6 Luna comparison](docs/luna-comparison.md) repeats the same tests and audits which evidence each model retrieved. The benchmark replays cached answers by default. Only its explicit `--live` option sends excerpts to OpenAI and can incur API charges.

The [retrieval comparison](docs/retrieval-comparison.md) tests separate answer searches, cross-market pair selection and one follow-up on rejected drafts. Replay the final experiment with `.venv-collector/bin/python -m collector.luna_benchmark --variant restated`.

The [unseen-topic test](docs/retrieval-holdout.md) compares the frozen original and redesigned pipelines on pet boarding, secondhand furniture and wedding dress rental. It includes a review of both accepted results.

The [six-topic evidence audit](docs/coverage.md) measures how much multilingual searches and targeted social searches add across 30 topic–country pairs. It includes a cached replay and links to the useful additions.

The [within-country behaviour pilot](docs/behaviours.md) checks for recurrent actions, requests and experiences in the expanded coworking and running-club samples. It runs separately from the public research refresh.

The [retrieval-first comparison](docs/behaviour-retrieval.md) tests local evidence search before Luna verification and one alternative hypothesis per rejected lead. Replay the recommended experiment with `.venv-collector/bin/python -m collector.behaviour_retrieval`.

The [insight quality evaluation](docs/insight-quality.md) scores verified leads on five dimensions and reports where proposals dropped out across the four held-out topics.

The [hypothesis-driven discovery comparison](docs/hypothesis-discovery.md) tests starting with individual accounts. The [ranked digest](docs/hypothesis-digest.md) separates interest scores from the evidence for recurrence.

The [cross-market discovery pilot](docs/market-comparison.md) compares responses to the same practical need across five markets and six topics. [Review the linked leads](docs/market-results.json) or replay with `.venv-collector/bin/python -m collector.market_discovery` using the local sample and caches.

The optional [bounded ReAct experiment](docs/market-react.md) uses verifier feedback to search for additional cross-market comparisons. [Compare all 19 leads and scores](docs/market-react-results.json).

The [native Luna function-calling benchmark](docs/market-native.md) compares the same six topics with four additional local evidence tools. [Inspect the results and tool attribution](docs/market-native-results.json).

The [speaker separation experiment](docs/market-speakers.md) rechecks saved source pairs with titles and replies isolated. [Compare the native run, merged retry and separated retry](docs/market-speaker-results.json).

The [interpretation and novelty experiment](docs/interpretation.md) generates competing explanations and tests each against additional evidence. [Review the paired results and proposed research questions](docs/interpretation-results.json).

The [Sol and Luna comparison](docs/sol-comparison.md) tests a stronger model for interpretation alone across six topics. [Inspect the drafts, evidence and votes](docs/sol-results.json).

The [selective escalation and Monid trial](docs/selective-comparison.md) routes unresolved pairs to Sol and searches for evidence of competing predictions. [Inspect the six-topic results](docs/selective-results.json).

The [observable behaviour trial](docs/observable-comparison.md) checks firsthand accounts, looks for recurrence and only then proposes interpretations. [Review the observations, sources and model votes](docs/observable-results.json).

The [behaviour-driven collection trial](docs/behaviour-collection.md) adds free Monid searches for observed actions and alternatives. [Review the six-topic evidence comparison](docs/behaviour-collection-results.json).

The geographic recording is complete and available as a dated archive. The current dataset contains **45 recorded windows across October 5–17, 2026**, covering **15 countries** with unequal source coverage and visible collection gaps. The Oxylabs recording subscription expired on October 18; saved recordings and scans work without the collector or proxy subscription.

- **Recording explorer:** country and profile selection, topic neighborhoods, shop spotlight, evidence links, country comparisons, timeline replay, an AI lens, and observed topic trends.
- **Keyword and concept scans:** saved geographic explorations, exact-link overlap, coverage-aware comparisons, local-language query settings, and curated cross-market concept bundles. New collection requires an available local scan service and valid proxy configuration.
- **Translations:** a precomputed English display layer for supported archive languages, plus optional local translation of scan headlines. Original text remains available.
- **Weekly briefings:** published All and Tech editions at `/briefings`. This is a separate evidence layer from the geographic recording; it is not an automatic continuation of the proxy experiment.

Public site: [Pulse](https://worldview-internet-city.allisonlixuan.chatgpt.site/). Its existing URL retains the earlier project name.

## Run locally

Requires Node.js/npm for the frontend and Python 3.12 for the optional collector and scan service.

```sh
npm ci
npm run dev
```

Open [localhost:3000](http://localhost:3000). The home page provides discovery and scan entry points; `/explore` opens the recording and `/briefings` opens weekly editions. Saved data needs no proxy credentials. The separately labeled synthetic demo is available for illustration.

To serve a static build:

```sh
npm run build
npm start
```

For the optional local scan and translation service:

```sh
python3 -m venv .venv-collector
.venv-collector/bin/python -m pip install -e '.[test,browser,embeddings,translations]'
npm run build
npm run scan:serve
```

Open [127.0.0.1:8787](http://127.0.0.1:8787). New scans require valid credentials, an unexpired subscription, and spendable traffic under the configured cap in ignored `.env.local`; starting the service does not renew these. See the [scan runbook](docs/live-scans.md) for query languages, translation models, source behavior, and API configuration.

## What the recording measures

Google News regional RSS feeds supply broad local news. YouTube supplies sampled search and gaming discovery, with coverage varying by country and date. Later search queries rotate sports, music, film/TV, gaming, culture, science/technology, and public affairs alongside AI anchors. Local-language and English-control observations stay separately labeled.

Google Search and direct social discovery were not reliable enough for the recurring panel. Bing's historical baseline was quarantined after irrelevant responses. On-demand scans support indexed social queries, but working TikTok, Instagram, X, and Reddit discovery is not established across countries. See [source feasibility](docs/source-feasibility.md) and [query methodology](docs/search-discovery.md).

One visitor represents one sampled result appearance, not a person or regional audience count. Shop size reflects sampled prominence; arrivals and departures require comparable successful observations. Failed or missed samples create gaps. Topic matching is conservative and can miss multilingual equivalence; exact-link overlap and topic-cluster overlap answer different questions.

Country/time views show first detection **within this recording**. Collection order does not establish where a story originated or how it spread. The city displays a bounded subset of topics; use List view to inspect all topics in a selected snapshot. Mobile, reduced-motion, and WebGL fallback views are supported.

## Data, publishing, and preservation

The frontend reads versioned files under `public/data/`. Its manifest points to an immutable recording; saved scans, translations, and briefings have separate indexes. Collection state, raw responses, credentials, and archive exports remain outside Git and public deployment.

The final evidence export includes SQLite, compressed raw responses, Parquet tables, and checksums. Restoration into an empty directory and equivalent publication were verified. Export files live locally under ignored `artifacts/`; a Git clone contains published normalized data, not the private raw archive.

Publishing local JSON does not update the hosted site. Build and redeploy to the **existing** Sites project in `.openai/hosting.json`. The site works independently of the collection machine.

See the [recording operations runbook](docs/recording-operations.md) for collection, optional watchlists, analysis, publishing, and archive commands.

## Verify

```sh
.venv-collector/bin/python -m pytest -q
npm run typecheck
npm test
npm run test:e2e
npm run build
```

## Documentation

- [Geographic scans and local translations](docs/live-scans.md)
- [Recording operations and preservation](docs/recording-operations.md)
- [Collector internals and budget accounting](collector/README.md)
- [Search queries and revisions](docs/search-discovery.md)
- [Source feasibility and limitations](docs/source-feasibility.md)
- [Public data contract](docs/data-contract.md)
- [Weekly briefing design](docs/superpowers/specs/2026-10-17-weekly-pulse-design.md)
