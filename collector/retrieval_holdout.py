"""Run the pre-registered holdout on private Monid reports. Defaults to offline replay."""
import argparse
from collections import Counter
from contextlib import contextmanager
import hashlib
import json
from pathlib import Path
from time import perf_counter

import httpx

from . import luna_benchmark as luna, reasoning as rf, research as research

CONFIG = Path('config/verifier/retrieval-holdout.json')
WORK = Path('.worldview/retrieval-holdout')


def frozen_config():
    for line in CONFIG.with_suffix('.sha256').read_text().splitlines():
        expected, name = line.split()
        if hashlib.sha256(Path(name).read_bytes()).hexdigest() != expected:
            raise ValueError(f'Frozen input has changed: {name}')
    return json.loads(CONFIG.read_text())


@contextmanager
def inputs(config):
    """Install literal topic names and translations for this process only."""
    saved = (rf.PUBLIC, rf.ROOT)
    if set(config['topics']).intersection(research.TOPICS):
        raise ValueError('Topic ID already registered')
    subjects = [item['terms'][0] for item in config['topics'].values()]
    if set(subjects).intersection(research.SUBJECTS):
        raise ValueError('Subject already registered')
    try:
        rf.PUBLIC, rf.ROOT = WORK/'reports', WORK/'runs'
        for topic, item in config['topics'].items():
            research.TOPICS[topic] = (item['label'], [tuple(item['terms'])])
            research.SUBJECTS[item['terms'][0]] = item['subject']
            research.THEMES[topic] = {}
        yield
    finally:
        rf.PUBLIC, rf.ROOT = saved
        for topic, subject in zip(config['topics'], subjects, strict=True):
            research.TOPICS.pop(topic, None)
            research.SUBJECTS.pop(subject, None)
            research.THEMES.pop(topic, None)


def snapshot(config):
    records = {}
    for topic, info in config['topics'].items():
        report, rows = rf.corpus(topic, config['batch'])
        if list(report['markets']) != config['markets'] or report['unavailable']:
            raise ValueError(f'Incomplete search sample for {topic}')
        records[info['terms'][0]] = rows
    fingerprints = {s:rf.sem.digest(rows) for s,rows in records.items()}
    path = WORK/'inputs.json'
    if path.exists() and json.loads(path.read_text()) != fingerprints:
        raise ValueError('Evidence no longer matches the frozen holdout')
    rf.save(path, fingerprints)
    return records


def usage(calls):
    return dict(requests=len(calls), input=sum(c['usage']['input_tokens'] for c in calls),
                output=sum(c['usage']['output_tokens'] for c in calls),
                apiSeconds=round(sum(c['seconds'] for c in calls),3),
                estimatedUSD=sum(luna.price(c['usage']) for c in calls)/1e8)


def summarize(entry, rows):
    if entry['input'] != rf.sem.digest(rows):
        raise ValueError('Evidence changed between runs')
    pool = entry['pool']
    parents = [rows[p['id']] for p in pool.values()]
    if len({r['url'] for r in parents}) != len(pool) or len(pool)>8:
        raise ValueError('Duplicate link or oversized pool')
    if max(Counter(r['market'] for r in parents).values(),default=0)>2:
        raise ValueError('Market cap exceeded')
    for item, parent in zip(pool.values(),parents,strict=True):
        n = item['reply']
        source = parent['comments'][n-1] if n else parent['text']
        if item['text'] != source[:240]:
            raise ValueError('Passage not bound to the original source')
    pair = entry.get('selection')
    sources = []
    if pair:
        for side in ('left','right'):
            answer = pair[side]
            key = answer['id']
            if key not in pool:
                sources.append(dict(id=key))
                continue
            row = rows[pool[key]['id']]
            sources.append(dict(id=key,market=row['market'],url=row['url'],fact=answer['fact']))
    return dict(poolIds=list(pool),question=pair and pair['question'],sources=sources,
                votes=entry.get('votes'),rejection=entry['rejection'],
                **{k:summarize(entry[k],rows) for k in ('first','beforeRewrite') if k in entry})


def compare(config, backend):
    records = snapshot(config)
    results = dict(model=backend.model, batch=config['batch'], evidence={}, variants={})
    for name, rows in records.items():
        results['evidence'][name] = dict(input=rf.sem.digest(rows), links=len(rows),
            markets=dict(Counter(r['market'] for r in rows.values())),
            replies=sum(len(r['comments']) for r in rows.values()))
    all_calls = {}
    active = rf.ACTIVE_MODEL.set(backend.model)
    token = rf.BENCHMARK_BACKEND.set(backend)
    try:
        for variant in config['variants']:
            backend.calls.clear()  # Share disk cache and cumulative spending limit.
            start = perf_counter()
            trials = rf.batch_run(list(config['topics']), config['batch'], variant=variant)
            elapsed = round(perf_counter()-start,3)
            plans = {s:e['axis'] for s,e in trials.items()}
            if results.setdefault('plans',plans) != plans:
                raise ValueError('Planning changed between arms')
            entries = {s:summarize(trials[s],rows) for s,rows in records.items()}
            results['variants'][variant] = dict(topics=entries, usage=usage(backend.calls.values()),
                passed=sum(r['rejection'] is None for r in entries.values()))
            all_calls.update(backend.calls)
            print(variant,elapsed,'seconds, estimated incremental spend so far',backend.spent/1e8)
    finally:
        rf.BENCHMARK_BACKEND.reset(token)
        rf.ACTIVE_MODEL.reset(active)
    results['uniqueUsage'] = usage(all_calls.values())
    path = WORK/'comparison.json'
    if path.exists() and json.loads(path.read_text()) != results:
        raise ValueError('Replay differs from the saved comparison')
    rf.save(path,results)
    return results


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--live',action='store_true', help='Allow billable Luna calls for uncached prompts')
    args = parser.parse_args()
    cfg = frozen_config()
    with inputs(cfg), httpx.Client(timeout=90, trust_env=False, follow_redirects=False) as client:
        runner = luna.Luna(client,args.live,limit_usd_cents=cfg['budgetCents'])
        if runner.model != cfg['model'] or rf.THINK.get():
            raise ValueError('Wrong model or reasoning mode')
        compare(cfg,runner)
