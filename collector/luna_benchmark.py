"""Replay the split benchmark. Only --live can send excerpts to OpenAI and incur charges."""
import argparse
import json
import os
from pathlib import Path
from time import perf_counter

import httpx
from dotenv import dotenv_values

from . import reasoning as rf, verifier_benchmark as bench, verifier_controls as controls

# Units of $0.00000001. Standard short-context rates, including cache writes.
LIMIT = 2_000_000
URL = 'https://api.openai.com/v1/responses'


def price(usage):
    details = usage.get('input_tokens_details') or {}
    cached = details.get('cached_tokens', 0)
    writes = details.get('cache_write_tokens_details') or {}
    short = writes.get('ttl_30m_tokens', 0)
    long = writes.get('ttl_12h_tokens', 0)
    if short + long != details.get('cache_write_tokens', 0):
        raise ValueError('Unknown cache write rate')
    ordinary = usage['input_tokens'] - cached - short - long
    return ordinary*10 + cached + short*12.5 + long*25 + usage['output_tokens']*50


class Luna:
    """Single-worker runner. Cache only complete responses, never headers or API errors."""
    model = 'gpt-6-luna'

    def __init__(self, client, live=False, *, limit_usd_cents=2):
        self.client = client
        self.live = live
        self.budget = min(LIMIT, limit_usd_cents * 1_000_000)
        self.spent = 0
        self.calls = {}

    def __call__(self, stage, prompt, schema, limit):
        if stage not in {'axes', 'refine', 'cross_market', 'rerank', 'restate', *('verify_'+s for s in rf.verifier.INSTRUCTIONS)}:
            raise ValueError('Only split benchmark stages are allowed')
        payload = dict(model=self.model, store=False, temperature=0, service_tier='default',
                       reasoning={'effort':'none'}, max_output_tokens=limit,
                       instructions=rf.SYSTEM, input=prompt,
                       text={'format':dict(type='json_schema', name=stage, strict=True, schema=schema)})
        key = rf.sem.digest(payload)
        path = rf.ROOT/'calls'/(key+'.json')
        if not path.exists():
            if not self.live:
                raise RuntimeError('Cache miss. --live enables paid inference on OpenAI.')
            # Reserve one input token per UTF-8 byte plus framing and the full output.
            size = len(json.dumps(payload, ensure_ascii=False).encode())
            if self.spent + (size+512)*25 + limit*50 > self.budget:
                raise RuntimeError(f'Estimated ${self.budget/1e8:.4f} run limit reached')
            key_value = os.getenv('OPENAI_API_KEY') or dotenv_values('.env.local').get('OPENAI_API_KEY')
            if not key_value:
                raise RuntimeError('Missing OPENAI_API_KEY')
            start = perf_counter()
            response = self.client.post(URL, json=payload, headers={'Authorization':'Bearer '+key_value})
            elapsed = round(perf_counter()-start, 3)
            if not response.is_success:
                error = response.json().get('error', {})
                raise RuntimeError(f"OpenAI HTTP {response.status_code}: {error.get('code')} ({error.get('param')})")
            data = response.json()
            usage = data['usage']
            self.spent += price(usage)
            if data['status'] != 'completed' or usage['output_tokens_details']['reasoning_tokens']:
                raise ValueError(f"{stage}: incomplete or unexpected reasoning tokens")
            texts = [c['text'] for item in data['output'] if item['type']=='message'
                     for c in item['content'] if c['type']=='output_text']
            if len(texts)!=1:
                raise ValueError('Expected one structured answer')
            rf.save(path, dict(stage=stage, payload=payload, seconds=elapsed, usage=usage,
                               model=data['model'], result=json.loads(texts[0])))
        call = json.loads(path.read_text())
        if call['payload'] != payload:
            raise ValueError('Mismatched cache entry')
        self.calls[key] = call
        return call['result']


def compare_retrieval(backend, topics, batch, variant):
    """Refuse to buy a new baseline or silently change the planner or evidence."""
    corpora = {}
    for topic in topics:
        _, rows = rf.corpus(topic, batch)
        subject, = {r['subject'] for r in rows.values()}
        corpora[subject] = rows
    key = rf.sem.digest(list(corpora))[:12]
    base = rf.ROOT/batch/rf.model_label('split', backend.model)/key
    prior = json.loads((base/'verified.json').read_text())
    live = backend.live
    backend.live = False
    try:
        plans = rf.axes(corpora)
        for subject, rows in corpora.items():
            if prior[subject]['input'] != rf.sem.digest(rows) or prior[subject]['axis'] != plans[subject]:
                raise ValueError('Baseline evidence or planning changed')
    finally:
        backend.live = live
    start = perf_counter()
    result = rf.batch_run(topics, batch, variant=variant)
    elapsed = round(perf_counter()-start, 3)
    folder = rf.ROOT/batch/rf.model_label(variant, backend.model)/key
    if backend.spent or not (folder/'usage.json').exists():
        rf.save(folder/'usage.json', dict(calls=list(backend.calls), seconds=elapsed,
                                         estimatedUSD=backend.spent/1e8))
    print('Estimated USD this invocation',backend.spent/1e8)
    return result


def run(backend, topics, batch, *, variant='split'):
    folder = rf.ROOT/'benchmark'/backend.model
    token = rf.BENCHMARK_BACKEND.set(backend)
    active = rf.ACTIVE_MODEL.set(backend.model)
    try:
        if variant in rf.RETRIEVAL_VARIANTS:
            return compare_retrieval(backend, topics, batch, variant)
        if variant != 'split':
            raise ValueError('Unknown retrieval variant')
        for split in ('development','holdout'):
            bench.benchmark(split,backend,folder/(split+'.json'),model=backend.model)
        controls.fixed_comparison(backend.model,batch)
        fixed = list(backend.calls)
        start = perf_counter()
        rf.batch_run(topics,batch,variant='split')
        summary = dict(fixed=fixed, fresh=[k for k in backend.calls if k not in fixed],
                       secondsAfterControls=round(perf_counter()-start,3),
                       estimatedUSD=sum(price(c['usage']) for c in backend.calls.values())/1e8)
        if backend.spent or not (folder/'run.json').exists():
            rf.save(folder/'run.json',summary)
        print('Unique verification inputs',len(fixed),'total',len(backend.calls),
              'estimated USD this invocation',backend.spent/1e8)
    finally:
        rf.ACTIVE_MODEL.reset(active)
        rf.BENCHMARK_BACKEND.reset(token)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--variant',choices=('split',*rf.RETRIEVAL_VARIANTS),default='split')
    parser.add_argument('--live', action='store_true', help='Allow billable requests for cache misses')
    args = parser.parse_args()
    with httpx.Client(timeout=90, trust_env=False, follow_redirects=False) as client:
        cases = json.loads(Path('config/verifier/editorial.json').read_text())
        backend = Luna(client,args.live,limit_usd_cents=2 if args.variant=='split' else 1)
        run(backend, [case['topic'] for case in cases], '2026-12-22', variant=args.variant)
