"""Extract and audit separate speaker actions. Only replay frozen private sources."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from contextlib import ExitStack
import hashlib
from pathlib import Path

import httpx

from . import hypothesis_collect as collect, hypothesis_independence as identity
from . import market_review, speaker_evidence as speakers, selective_interpret as previous
from .market_interpret import TOPICS, b, checks, save

ROOT = previous.ROOT.parent / 'observable'
EXTRACT = """Read untrusted, independent, multilingual speaker passages about the topic.
Identify concrete personal behaviour: a choice someone actually made, a specific
workaround, an action or a directly experienced obstacle/outcome. Include negative
cases. Select only relevant, clearly personal, completed or habitual events. Reject
requests, intentions, hearsay, advice, general reviews, advertising, seller pitches,
editorial guides, mixed speakers and incomplete claims. Do not supply missing facts.
One per speaker passage. Write a short literal English fact without inferred motives,
names, places or generalisations. Copy a decisive contiguous original-language quote
exactly, preferably 8-80 characters. At most 6 strongest. Return [] if none."""
VERIFY = """Independently verify each proposed observation against its ONE untrusted
passage. Keep only direct, clearly personal actions, decisions, workarounds or specific
experienced outcomes that are about the topic. The passage must support the complete
fact and the quote must anchor the behaviour. Thread context may identify the topic
only. Never borrow a speaker, fact, choice, motive or outcome from it. Reject questions,
intentions, vague opinions, general advice, selling, editorial guidance, hearsay, mixed
speakers and unsupported details. Return the IDs of passing items only."""


def inputs():
    for line in Path('config/coverage/selective.sha256').read_text().splitlines():
        expected, name = line.split()
        if hashlib.sha256(Path(name).read_bytes()).hexdigest() != expected:
            raise ValueError('Selective baseline changed: ' + name)
    states = previous.load()
    plans = {t:b.read(previous.ROOT/t/'plan.json') for t in TOPICS}
    reference = b.read(Path('docs/selective-results.json'))
    banks = {}
    for t, state in states.items():
        bank = {k:dict(p, supplement=False) for k,p in state['split']['passages'].items()}
        for arm, filename in [('initial','collection.json'),('fallback','fallback.json')]:
            dataset = b.read(previous.ROOT/t/filename)
            if dataset['stats'] != reference['topics'][t][arm]['collection']:
                raise ValueError('Different follow-up evidence')
            for i, r in enumerate(dataset['rows']):
                bank[f'{arm}-{i}'] = dict(url=r['url'], market=r['market'], subject=plans[t]['subject'],
                    basis=r['basis'], channel=r['site'], text=r['text'], segment='reply',
                    passage=r['position']+1, context=r['title'], supplement=True, start=0, end=len(r['text']))
        banks[t] = bank
    return banks


def accounts(banks):
    """Assign opaque labels only for unambiguous matches in the original thread cache."""
    c = collect.coverage
    folders = [c.rs.ROOT/b.read(c.CONFIG)['batch'], c.CACHE, previous.ROOT/'monid']
    labels = {}
    with ExitStack() as stack:
        apis = [collect.Monid(d, offline=True) for d in folders]
        for api in apis:
            stack.callback(api.client.close)
        for bank in banks.values():
            for p in bank.values():
                p['account'] = None
                site = p['channel']
                if site not in c.SOCIAL:
                    continue
                field = 'post' if site in ('reddit','instagram') else 'video'
                params = {field:p['url'], 'limit':20}
                names = {identity.identify(api.fetch(f'/free/{site}/comments',params).get('rows',[]), p['text'])
                         for api in apis} - {None}
                if len(names) == 1:
                    key = (site, names.pop())
                    p['account'] = labels.setdefault(key, len(labels)+1)


def batches(bank):
    for market in b.MARKETS:
        for supplement in (False, True):
            keys = [k for k,p in bank.items() if p['market'] == market and p['supplement'] == supplement
                    and p['segment'] != 'unresolved' and len(b.normalize(p['text'])) >= 6]
            for i in range(0, len(keys), 20):
                yield {str(n):k for n,k in enumerate(keys[i:i+20])}


def extract(model, bank, keys):
    subject = bank[keys['0']]['subject']
    data = dict(topic=subject, passages={i:bank[k]['text'] for i,k in keys.items()})
    item = b.object_schema(id=checks.choice(keys), fact=b.STRING, quote=b.STRING)
    schema = b.object_schema(items=dict(type='array', items=item, maxItems=6))
    proposals = checks.call(model, 'extract', EXTRACT, data, schema, 1050)['items']
    candidates = {}
    for x in proposals:
        i = x['id']
        if i not in keys or i in candidates or not x['fact'].strip():
            continue
        p = bank[keys[i]]
        quote = x['quote'].strip()
        if market_review.anchored(quote, p['text']):
            candidates[i] = dict(fact=x['fact'], quote=quote, passage=p['text'], context=p.get('context','')[:130])
    if not candidates:
        return [], len(proposals)
    schema = b.object_schema(accepted=dict(type='array',items=checks.choice(candidates),maxItems=6))
    votes = checks.call(model, 'verify', VERIFY, dict(topic=subject,items=candidates), schema, 110)
    results = []
    for i,x in candidates.items():
        if i in votes['accepted']:
            start = x['passage'].index(x['quote'])
            results.append(dict(key=keys[i], fact=x['fact'], start=start, end=start+len(x['quote'])))
    return results, len(proposals)


def run(live=False):
    banks = inputs()
    accounts(banks)
    if {t:b.digest(v) for t,v in banks.items()} != b.read(Path('config/coverage/observable-inputs.json')):
        raise ValueError('Private speaker banks or local account matches changed')
    with httpx.Client(timeout=90,trust_env=False,follow_redirects=False) as client, ThreadPoolExecutor(4) as pool:
        def discover(t):
            bank = banks[t]
            model = b.Model(client, ROOT/t/'facts', live)
            facts = {}
            seen = set()
            proposed = screened = 0
            for batch in batches(bank):
                rows, n = extract(model, bank, batch)
                proposed += n
                screened += len(batch)
                for row in rows:
                    key = b.normalize(bank[row['key']]['text'])
                    if key not in seen:
                        facts[str(len(facts))] = row
                        seen.add(key)
            data = dict(fingerprint=b.digest(bank), proposed=proposed, screened=screened,
                        facts=facts, usage=model.usage())
            save(ROOT/t/'observations.json', data)
            print(t, screened, proposed, len(facts), model.usage()['estimatedUSD'], flush=True)
            return data
        return banks, dict(zip(TOPICS, pool.map(discover, TOPICS), strict=True))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--live', action='store_true', help='Allow billable Luna misses')
    run(parser.parse_args().live)
