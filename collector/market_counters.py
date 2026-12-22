"""Retrieve independent corroboration and crossovers for both sides of every comparison."""
from . import semantic
from .market_seeds import ROOT, TOPICS, b, save

STAGES = ('pairs','alternatives','choices','routes')


def candidates(folder,bank,stages=STAGES):
    supported = set(bank['anchors'])
    supported.update(k for k,x in b.read(folder/'extended.json')['checked'].items()
                     if x['verdict']=='support')
    seen = set()
    for stage in stages:
        run = b.read(folder/(stage+'.json'))
        if run['fingerprint']!=b.digest(bank):
            raise ValueError('Stale match candidates')
        for p in run['pairs']:
            if p['reason']!='accepted':
                continue
            a,r = (bank['passages'][p[k]] for k in ('a','b'))
            urls = frozenset(b.url_key(x['url']) for x in (a,r))
            if p['a'] not in supported or len(urls)!=2 or a['market']==r['market']:
                raise ValueError('Invalid source pair')
            if urls not in seen:
                yield dict(p,stage=stage)
                seen.add(urls)


def rank(bank,draft,scores,n=2):
    ps = bank['passages']
    original = {b.url_key(ps[draft[k]]['url']) for k in ('a','b')}
    out = {}
    for role in ('left','right'):
        for side in ('a','b'):
            market = ps[draft[side]]['market']
            seen = original.copy()
            ranked = sorted((key for key,p in ps.items() if p['market']==market),
                            key=lambda key:-scores[role][key])
            ids = []
            for key in ranked:
                url = b.url_key(ps[key]['url'])
                if url not in seen:
                    ids.append(key)
                    seen.add(url)
                if len(ids)==n:
                    break
            out[role+'_'+side] = ids
    return out


def run(initial=False):
    texts = []
    jobs = []
    def index(text):
        texts.append(semantic.mask_places(text))
        return len(texts)-1
    for topic in TOPICS:
        folder = ROOT/topic
        bank = b.read(folder/'search.json')
        passages = {k:index(p['text']) for k,p in bank['passages'].items()}
        pairs = list(candidates(folder,bank,STAGES[:-1] if initial else STAGES))
        queries = [{side:index(p[side]) for side in ('left','right')} for p in pairs]
        jobs.append((folder,bank,passages,pairs,queries))
    vectors = semantic.embed(texts)
    for folder,bank,passages,pairs,queries in jobs:
        for draft,query in zip(pairs,queries,strict=True):
            scores = {role:{k:float(vectors[i]@vectors[j]) for k,i in passages.items()}
                      for role,j in query.items()}
            draft['searches'] = rank(bank,draft,scores)
        name = 'counters-first.json' if initial else 'counters.json'
        save(folder/name,dict(pairs=pairs,fingerprint=b.digest(bank)))
        print(folder.name,len(pairs))


if __name__=='__main__':
    run()
