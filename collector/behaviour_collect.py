"""Zero-price Monid collection. Private, cache-only by default, with bounded fan-out."""
import argparse
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from time import perf_counter, sleep

from .behaviour_search import ROOT, TOPICS, collect, b, prepare, save
from .monid import Monid, WEB, SOCIAL


def request(q):
    params = q.web()
    if q.source == 'web':
        params['include_domains'] = collect.DOMAINS
    return WEB, params


def prefetch(requests, stage):
    offline = Monid(ROOT/'monid', offline=True)
    try:
        jobs = [(ep,data) for ep,data in requests if offline.fetch(ep,data)['status']=='uncached']
    finally:
        offline.client.close()
    if not jobs:
        return
    api = Monid(ROOT/'monid')
    start = perf_counter()
    def fetch(ep,data):
        result = api.fetch(ep,data)
        if result['status'] not in ('ok','empty'):
            raise RuntimeError(f"Monid {ep}: {result['status']}. No paid fallback.")
    try:
        with ThreadPoolExecutor(4) as workers:
            pending = []
            for ep,data in jobs:
                for future in pending:
                    if future.done():
                        future.result()
                if ep not in api.checked:
                    fetch(ep,data)
                else:
                    pending.append(workers.submit(fetch, ep, data))
                if ep==WEB:
                    sleep(2.3)
            for future in pending:
                future.result()
    finally:
        api.client.close()
        log = ROOT/'timing.json'
        last = b.read(log) if log.exists() else []
        save(log,last+[dict(stage=stage,calls=api.calls,seconds=round(perf_counter()-start,2))])


def collect_searches(jobs,live):
    if live:
        prefetch([request(q) for _,_,q in jobs],'search')

def replay(api,endpoint,data):
    response = api.fetch(endpoint,data)
    if response['status'] not in ('ok','empty'):
        raise RuntimeError('Missing free Monid response: '+endpoint)
    return response['rows']


def select(candidates, seen):
    locations = defaultdict(set)
    for row in candidates:
        locations[collect.thread(row['url'])].add(row['market'])
    selected = []
    for _ in range(3):
        for t,m in dict.fromkeys((x['topic'],x['market']) for x in candidates):
            intents = {x['intent'] for x in selected if (x['topic'],x['market'])==(t,m)}
            eligible = [x for x in candidates if x['topic']==t and x['market']==m and
                        collect.thread(x['url']) not in seen and len(locations[collect.thread(x['url'])])==1]
            if not eligible:
                continue
            best = min(eligible,key=lambda x:(x['basis']!='local community',
                        x['intent'] in intents,x['rank'],x['site']!='reddit'))
            seen.add(collect.thread(best['url']))
            selected.append(best)
    return selected


def find_threads(api, banks, jobs, stats):
    seen = {collect.thread(p['url']) for bank in banks.values() for p in bank.values()}
    candidates = []
    with collect.coverage.trial.inputs(collect.coverage.trial.frozen_config()):
        for t,intent,q in jobs:
            hits = replay(api,*request(q))
            stats[t].update(searches=1,hits=len(hits))
            for index,hit in enumerate(hits):
                row = collect.evidence.evidence(t,q,hit)
                if not row or row['basis']=='multiple places' or row['source'] not in SOCIAL:
                    continue
                stats[t]['qualified'] += 1
                candidates.append(dict(topic=t,subject=q.subject,market=q.market,site=row['source'],
                    basis=row['basis'],title=b.redact(row['title']),url=row['url'],intent=intent,rank=index))
    return select(candidates,seen)


def comment_request(row):
    site = row['site']
    field = 'post' if site in ('reddit','instagram') else 'video'
    return '/free/'+site+'/comments', {field:row['url'],'limit':20}


def known_accounts(banks):
    from .behaviour_search import base
    from .hypothesis_independence import identify
    c = collect.coverage
    folders = [c.rs.ROOT/b.read(c.CONFIG)['batch'], c.CACHE, base.previous.ROOT/'monid']
    apis = [Monid(folder,offline=True) for folder in folders]
    labels = {}
    try:
        for bank in banks.values():
            for p in bank.values():
                if not p['account']:
                    continue
                ep,params = comment_request(dict(site=p['channel'],url=p['url']))
                names = {identify(api.fetch(ep,params).get('rows',[]),p['text']) for api in apis} - {None}
                name, = names
                key = (p['channel'],name)
                if labels.setdefault(key,p['account'])!=p['account']:
                    raise ValueError('Ambiguous account mapping')
    finally:
        for api in apis:
            api.client.close()
    return labels


def rows(api,banks,threads,stats):
    from .hypothesis_independence import account
    labels = known_accounts(banks)
    seen = {b.normalize(p['text']) for bank in banks.values() for p in bank.values()}
    additions = {t:{} for t in TOPICS}
    for item in threads:
        t = item['topic']
        site = item['site']
        comments = replay(api,*comment_request(item))
        stats[t].update(threads=1,rawComments=len(comments))
        for index,x in enumerate(comments[:20]):
            text = b.redact(collect.evidence.clean(x.get('text')))[:1000]
            key = b.normalize(text)
            if len(key)<12 or key in seen:
                continue
            seen.add(key)
            name = account(x.get('author'))
            label = labels.setdefault((site,name),len(labels)+1) if name else None
            ref = 'new-'+str(len(additions[t]))
            additions[t][ref] = dict(channel=site,subject=item['subject'],market=item['market'],
                url=item['url'],context=item['title'],passage=index+1,segment='reply',text=text,
                start=0,end=len(text),account=label,supplement=True)
            stats[t]['screenable'] += 1
    return additions


def run(live=False,plan_live=False):
    banks,plans,jobs = prepare(plan_live)
    collect_searches(jobs,live)
    api = Monid(ROOT/'monid',offline=True)
    stats = {t:Counter() for t in TOPICS}
    try:
        threads = find_threads(api,banks,jobs,stats)
        print('Selected',Counter((x['topic'],x['market']) for x in threads),flush=True)
        if live:
            prefetch([comment_request(x) for x in threads],'comments')
        additions = rows(api,banks,threads,stats)
    finally:
        api.client.close()
    snapshot = dict(plans=plans,stats=stats,threads=threads,additions=additions)
    path = ROOT/'sample.json'
    if path.exists() and b.digest(b.read(path))!=b.digest(snapshot):
        raise ValueError('Frozen behaviour sample changed')
    save(path,snapshot)
    print(stats,flush=True)
    return banks,snapshot


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--live-monid',action='store_true',help='Permit verified free endpoints only')
    parser.add_argument('--live-luna',action='store_true',help='Allow billable planning cache misses')
    args = parser.parse_args()
    run(args.live_monid,args.live_luna)
