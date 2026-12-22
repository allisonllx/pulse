"""Search every other market by the practical issue. No manual judgments."""
from collections import Counter
from time import perf_counter

from . import market_seeds as ms
from . import semantic
from .coverage import labeled
from .monid import save

b = ms.b


def prepare(topic,sample,codes):
    run = b.read(ms.ROOT/topic/'seeds.json')
    passages,anchors = {},{}
    for _,m,rows in b.cells(sample,[topic]):
        cell = run['cells'][m]
        if b.digest(rows)!=cell['fingerprint']:
            raise ValueError('Seed evidence changed')
        for key,(r,j,text) in ms.source_map(rows).items():
            passages[m+key] = dict(market=m,text=text,url=r['url'],channel=r['source'],
                                   arm=r['arm'],passage=j,subject=r['subject'],
                                   context=b.passages(r)[0][:120] if j else '',
                                   discussion=codes[(topic,m,r['url'])][j].startswith('D'))
        for s in cell['signals']:
            if s['verdict']!='support':
                continue
            key = m+s['key']
            if (passages[key]['url']!=s['url'] or passages[key]['text']!=s['text']
                    or not s['quote'] or s['quote'] not in s['text']):
                raise ValueError('Invalid anchor')
            anchors[key] = dict(need=s['need'],fact=s['fact'],kind=s['kind'])
    return dict(topic=topic,passages=passages,anchors=anchors)


def shortlist(bank,anchor,similarity):
    """Balance validated signals, consumer discussion, and unrestricted semantic results."""
    passages = bank['passages']
    origin = passages[anchor]
    ranked = sorted(similarity,key=lambda k:-similarity[k])
    matches = []
    seen = {b.url_key(origin['url'])}
    for m in b.MARKETS:
        if m==origin['market']:
            continue
        local = [k for k in ranked if passages[k]['market']==m]
        for strategy in ('validated','discussion','semantic'):
            for k in local:
                p = passages[k]
                if strategy=='validated' and k not in bank['anchors']:
                    continue
                if strategy=='discussion' and not p['discussion']:
                    continue
                url = b.url_key(p['url'])
                if url in seen:
                    continue
                seen.add(url)
                matches.append(dict(id=k,via=strategy,similarity=round(similarity[k],5)))
                break
    return matches


def run():
    ms.check_lock()
    sample = b.read(b.SAMPLE/'sample.json')
    codes = {(r['topic'],r['market'],r['url']):r['codes'] for r in labeled(sample,local=False)}
    banks = [prepare(t,sample,codes) for t in ms.TOPICS]
    texts,ids = [],{}
    for bank in banks:
        for key,p in bank['passages'].items():
            ids[bank['topic'],key] = len(texts)
            texts.append(semantic.mask_places(p['text']))
        for key,a in bank['anchors'].items():
            ids[bank['topic'],key,'query'] = len(texts)
            texts.append(semantic.mask_places(a['need']))
    start = perf_counter()
    vectors = semantic.embed(texts)
    for bank in banks:
        topic = bank['topic']
        for key,a in bank['anchors'].items():
            query = vectors[ids[topic,key,'query']]
            scores = {k:float(query@vectors[ids[topic,k]]) for k in bank['passages']}
            a['matches'] = shortlist(bank,key,scores)
        save(ms.ROOT/topic/'search.json',bank)
        print(topic,len(bank['passages']),len(bank['anchors']),
              sum(len(a['matches']) for a in bank['anchors'].values()),flush=True)
    print('Local seconds',round(perf_counter()-start,2))


if __name__=='__main__':
    run()
