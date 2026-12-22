# Phase 2 · Three unseen topics

Pulse produced **zero cross-market leads** on the 22 December 2026 Singapore batch. More comments alone did not solve the discovery problem. The frozen engine needs two different supported actions on the same decision, from different markets. Across the three topics just one link passed both the semantic threshold and the wording check. A [Bali coworking discussion](https://www.reddit.com/r/bali_live/comments/1kn6jht) called a workspace budget-friendly.

| Topic | Eligible links | Replies at 3 attempts | Replies at 10 attempts | Semantic candidates at 10 | Also passed wording | Cross-market groups | Leads |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| [Running clubs](http://127.0.0.1:8787/research/#running) | 93 | 11 | 49 | 10 | 0 | 12 | 0 |
| [Blind boxes](http://127.0.0.1:8787/research/#blindboxes) | 103 | 31 | 71 | 9 | 0 | 18 | 0 |
| [Coworking spaces](http://127.0.0.1:8787/research/#coworking) | 102 | 27 | 32 | 61 | 1 | 13 | 0 |
| Total | 298 | 69 | 152 | 80 | 1 | 43 | 0 |

Each topic used the same five markets and search channels as the original pilot. The two samples use identical search results. The larger includes the smaller and is **one collection batch**, so it cannot test persistence over time. Of 30 attempted threads, 17 returned comments. Replies are deduplicated within threads. One multi-market link was excluded. Monid reported zero USD for all 90 searches and 30 comment calls.

The semantic candidate count covers distinct links with at least one passage meeting the original score threshold. A loose similarity match can be irrelevant. The 43 groups span markets, but may simply contain similar lists or advertisements. With zero qualifying comparisons, the generation and source-removal stages had no findings to evaluate. There is no basis for interpreting this result as evidence of similar national preferences.

## What the engine missed

These are **manual spot checks** from the saved snippets. They did not enter scoring. They illustrate questions a discovery system could ask. Each comparison describes specific examples.

- **Who organises the run?** [Seoul’s 7979 programme](https://sports.seoul.go.kr/main/board/10/8261/board_view.do) describes a free city programme on Thursday evenings. [ASICS Singapore](https://www.asics.com/sg/en-sg/mk/runningclub) describes weekly training led by experienced runners. This raises a question about how cities and brands bring people into a sport.
- **What is the buyer paying for?** A [Jakarta promotion](https://www.instagram.com/reel/DeMDJxKpiyH) offers a free blind box for reaching a spending threshold. A [Korea-related resale post](https://www.reddit.com/r/girlsundpanzer/comments/1oqoq1p) prices opened boxes with identified figures and fully sealed boxes separately. The promotional and resale contexts differ. The listings cannot isolate a price premium for surprise.
- **How much time does a customer need to buy?** A [Tokyo private booth listing](https://comolu.jp/facility/tokyo/tokyonihonbashi) advertises stays as short as 15 minutes for video calls or interviews. A [Bangkok recommendation](https://www.reddit.com/r/bangkok/comments/1vcdjmb) describes a 24-hour space free after registration. Compare privacy for one call with access to a desk at any hour. A commercial listing and a recommendation may emphasise different things.

## Reproduce the test

The code fingerprints in `config/phase2/frozen.sha256` cover the collection and analysis modules, including the new topic translations. The three new topics have no custom keyword themes, discovery prompts or action rules. The depth comparison is implemented separately in `collector/validation.py`. The small sample preserves empty attempts in the original order. Each deeper report shows whether the original comparison survived and whether the same pair still ranks first after removing each channel.

```sh
shasum -a 256 -c config/phase2/frozen.sha256
.venv-collector/bin/python -m collector.validation all --batch 2026-12-22 --offline
```

Replay needs the private cache on the collection machine. To run another live batch, use `python -m collector.validation all` in the collector environment. The local worker also uses validation for each of these three topics. The page displays the latest report. Save copies before a refresh if you need to compare public snapshots. A future experiment with changed rules should have its own version and genuinely unseen topics.

## Recommendation

Stay in phase 2. The next experiment should extract source-backed actions and constraints before deciding what question to compare. Use these three topics as development cases from now on. Evaluate a new version on different topics, keeping the original text, market and thread checks, and require repeated support on both sides before advancing to recurring summaries.
