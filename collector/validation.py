"""Measure the frozen comparison engine on unseen subjects and nested samples."""
from __future__ import annotations

import argparse
from collections import Counter
from copy import deepcopy
from datetime import date
import hashlib
from pathlib import Path

from . import contrasts, holdout, insights, research, semantic
from .monid import Monid, save


def verify(path=Path('config/phase2/frozen.sha256')):
    for line in path.read_text().splitlines():
        expected, name = line.split()
        if hashlib.sha256(Path(name).read_bytes()).hexdigest() != expected:
            raise ValueError(f'{name} changed since the holdout was registered.')
    return hashlib.sha256(path.read_bytes()).hexdigest()


def baseline(report):
    """Keep the first three attempts, including failed attempts, on the very same links."""
    small = deepcopy(report)
    groups = small['markets']
    offset = 2 * list(research.TOPICS).index(report['topic'])
    kept = {i['url'] for i in research.select_threads(groups, holdout.THREADS[0], offset)}
    for group in groups.values():
        for item in group['items']:
            if item['url'] not in kept:
                item.pop('comments', None)
    return small


def signature(finding):
    return (finding['subject'], finding['lens'],
            tuple(sorted((s['fact'],s['refs'][0]['market']) for s in finding['sides'])))


def semantic_candidates(records):
    """Diagnostic before the literal evidence test, never used for ranking."""
    parts = semantic.units(records)
    if not parts:
        return 0
    probes = [q for _, _, options in contrasts.LENSES for _, q in options]
    scores = semantic.embed(probes) @ semantic.embed([part['text'] for part in parts]).T
    return len({records[part['key']]['url'] for part, high in zip(parts, scores.max(axis=0))
                if float(high) >= contrasts.MIN_SIMILARITY})


def snapshot(report, records, votes, findings):
    comments = [item['comments'] for g in report['markets'].values()
                for item in g['items'] if 'comments' in item]
    markets = Counter(r['market'] for r in records.values())
    matched = {url for matches in votes.values() for url in matches}
    # Re-rank after excluding each channel. Never treat a replacement pair as replication.
    lost = [[] for _ in findings]
    if findings:
        for source in sorted({r['source'] for r in records.values()}):
            kept = {k:{u:h for u,h in matches.items() if records[h['key']]['source'] != source}
                    for k,matches in votes.items()}
            surviving = {signature(f) for f in contrasts.rank_pairs(records, kept)}
            for i,f in enumerate(findings):
                if signature(f) not in surviving:
                    lost[i].append(source)
    support = [min(len(s['refs']) for s in f['sides']) for f in findings]
    return dict(links=len(records), markets=dict(markets), attempts=len(comments),
                threads=sum(bool(c['sample']) for c in comments),
                commentStatus=dict(Counter(c['status'] for c in comments)),
                comments=sum(len(r['comments']) for r in records.values()),
                matched=len(matched), leads=len(findings), lost=lost,
                repeated=sum(n >= 2 for n in support),
                robust=sum(n >= 2 and not missing for n,missing in zip(support,lost)))


def validate(report, batch):
    fingerprint = verify()
    if report['topic'] not in holdout.TOPICS or report['unavailable']:
        raise ValueError('A completed phase 2 search report is required.')
    snapshots = []
    pairs = []
    for sample in (baseline(report), report):
        records = semantic.observations(sample, batch)
        votes = contrasts.collect(records)
        findings = contrasts.compare(records,votes)
        snapshots.append(dict(snapshot(sample, records, votes, findings),
                              candidates=semantic_candidates(records)))
        pairs.append({signature(f) for f in findings})
    # This descriptive diagnostic never feeds back into the comparison engine.
    groups = semantic.discover(records)
    cross = [g for g in groups if len(g['markets']) >= 2]
    examples = []
    for group in cross[:3]:
        refs = {}
        for key in group['keys']:
            row = records[key]
            refs.setdefault(row['market'], {k:row[k] for k in ('market','index','url')})
        examples.append(list(refs.values()))
    result = insights.build(report, batch)
    if {signature(f) for f in result['findings']} != pairs[1]:
        raise ValueError('The published comparisons differ from the frozen evaluation.')
    result['validation'] = dict(fingerprint=fingerprint, baseline=snapshots[0], extended=snapshots[1],
                                retained=len(pairs[0] & pairs[1]), groups=len(groups),
                                crossMarket=len(cross), examples=examples)
    return result


def publish(report, batch, directory=research.PUBLIC.parent/'insights'):
    result = validate(report,batch)
    save(directory / (report['topic']+'.json'), result)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('topic', choices=[*holdout.TOPICS,'all'])
    parser.add_argument('--batch',type=lambda s:date.fromisoformat(s).isoformat(),default=research.today())
    parser.add_argument('--offline',action='store_true')
    args = parser.parse_args()
    verify()
    api = Monid(research.ROOT / args.batch, offline=args.offline)
    try:
        for topic in holdout.TOPICS if args.topic=='all' else [args.topic]:
            report = research.research(api,topic,research.MARKETS,comments=holdout.THREADS[1])
            result = validate(report,args.batch)
            research.publish(report)
            save(research.PUBLIC.parent/'insights'/f'{topic}.json',result)
            print(topic, result['validation']['extended'], 'live calls so far', api.calls,flush=True)
    finally:
        api.client.close()


if __name__ == '__main__':
    main()
