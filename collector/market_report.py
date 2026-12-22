"""Export linked research leads without the private passages or verification quotes."""
from collections import Counter
import re

from .luna_benchmark import price, Luna
from .market_counters import STAGES
from .market_seeds import ROOT, TOPICS, b, save


def priority(lead):
    experiences = sum(lead[s]['voice']=='experience' for s in ('left','right'))
    return (lead['interestScore'],lead['fit']=='response' and experiences==2,
            lead['fit']!='shared',experiences)


def review_flags(passage, proposed, voice):
    flags = []
    original = proposed if proposed in ('request','advice') else 'experience'
    if voice!=original:
        flags.append('speaker role changed during review')
    if passage['passage']==0 and re.search(r'[?？]\s*\w',passage['text']):
        flags.append('possible question and reply in one excerpt')
    return flags


def make_lead(row, draft, passages):
    v = row['review']

    def source(key):
        p = passages[key]
        return dict(market=b.MARKETS[p['market']][0],url=p['url'],passage=p['passage'])

    def side(name, key):
        role = draft[name+'Kind']
        voice = v[name]['voice']
        return dict(source(row[key]),voice=v[name]['voice'],answer=v[name]['answer'],
                    proposedRole=role,flags=review_flags(passages[row[key]],role,voice))

    hits = [dict(source(h['key']),side=h['side'],cross=h['cross']) for h in row['hits']]
    return dict(question=v['question'],fit=v['fit'],confidence=row['confidence'],
                interestScore=v['interest'],interest=['ordinary','useful','standout'][v['interest']],
                left=side('left','a'),right=side('right','b'),additionalSources=hits,
                followup=v['followup'],stage=row['stage'])


def summarize(folder):
    bank = b.read(folder/'search.json')
    cells = b.read(folder/'seeds.json')['cells']
    counters = b.read(folder/'counters.json')
    review = b.read(folder/'review.json')
    extra = b.read(folder/'extended.json')
    stages = {name:b.read(folder/(name+'.json')) for name in STAGES}
    fingerprint = b.digest(bank)
    if any(x['fingerprint']!=fingerprint for x in (counters,review,extra,*stages.values())):
        raise ValueError('Inconsistent market run')
    calls = [b.read(path) for path in (folder/'calls').glob('*.json')]
    results = review['results']
    leads = []
    for draft,row in zip(counters['pairs'],results,strict=True):
        if any(row[k]!=draft[k] for k in ('a','b','stage')):
            raise ValueError('Mismatched review')
        if row['reason']=='accepted':
            leads.append(make_lead(row,draft,bank['passages']))
    leads.sort(key=priority,reverse=True)
    stats = dict(threads=sum(c['threads'] for c in cells.values()),
                 replies=sum(c['replies'] for c in cells.values()),
                 passages=len(bank['passages']),
                 proposed=sum(len(c['signals']) for c in cells.values()),
                 validated=len(bank['anchors']),
                 searchSlots=sum(len(a['matches']) for a in bank['anchors'].values()),
                 extraProposed=len(extra['checked']),
                 extraValidated=sum(s['verdict']=='support' for s in extra['checked'].values()),
                 drafts=sum(len(x['pairs']) for x in stages.values()),
                 reviewed=len(results),leads=len(leads),
                 uniqueSources=len({b.url_key(x[k]['url']) for x in leads for k in ('left','right')}),
                 corroborated=sum(x['confidence']=='additional support on both sides' for x in leads),
                 searches=sum(len(d['searches']) for d in counters['pairs']),
                 calls=len(calls),apiSeconds=round(sum(c.get('seconds',0) for c in calls),3),
                 estimatedUSD=sum(price(c['usage']) for c in calls)/1e8)
    return dict(topic=folder.name,fingerprint=fingerprint,stats=stats,
                threads={m:c['threads'] for m,c in cells.items()},
                decisions=dict(Counter(x['reason'] for x in results)),leads=leads)


def report():
    topics = [summarize(ROOT/t) for t in TOPICS]
    totals = {k:round(sum(t['stats'][k] for t in topics),10) for k in topics[0]['stats']}
    data = dict(model=Luna.model,scope='Automated exploratory leads. Market labels describe sources. '
                'Speaker roles and summaries require review. No population inference.',
                totals=totals,topics=topics)
    save(ROOT/'summary.json',data)
    return data


if __name__=='__main__':
    print(report()['totals'])
