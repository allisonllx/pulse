"""Publish comparison notes, with no raw source text or unconfirmed evidence links."""
from collections import Counter
import hashlib
from pathlib import Path

from . import market_interpret as first, market_interpret_eval as evaluation
from .market_interpret import OUTPUT, TOPICS, b, save
from .luna_benchmark import price


def priority(row):
    if row.get('outcome')!='new':
        return (False,0,0)
    scores=[v['new'] for v in row['votes']]
    return (True,min(s['novelty'] for s in scores),
            min(s['novelty']+s['depth']+s['value'] for s in scores))


def safe_export(bank,item):
    # The initial retrieval vote is provisional. Only display independently checked matches.
    direct=[x for x in item['matches'] if x['check']['decision']=='direct']
    row=evaluation.export(bank,dict(item,matches=direct))
    row['candidateMatches']=len(item['matches'])
    row['directMatches']=len(direct)
    if row.get('outcome')=='grounding disputed':
        for k in ('primary','alternative','question','matches','test'):
            row.pop(k,None)
    return row


def stats(rows):
    paired=[r for r in rows if r['scope']=='matched']
    consistent=sum(r['outcome']=='new' and all(v['new']['novelty']==2 for v in r['votes']) for r in paired)
    return dict(evaluation.summary(rows),topNoveltyWins=consistent,
                screenedSlots=sum(x['screened'] for x in rows),
                candidateMatches=sum(x['candidateMatches'] for x in rows),
                directMatches=sum(x['directMatches'] for x in rows))


def run():
    for line in Path('config/coverage/interpretation.sha256').read_text().splitlines():
        hash_value,path=line.split()
        if hashlib.sha256(Path(path).read_bytes()).hexdigest()!=hash_value:
            raise ValueError('Experiment inputs changed: '+path)
    source=b.read(first.REFERENCE)
    states=first.prepare()
    costs=Counter()
    results=[]
    for t,row in zip(TOPICS,source['topics'],strict=True):
        folder=OUTPUT/t
        data=b.read(folder/'revised.json')
        ratings=b.read(folder/'rank.json')
        if ratings['fingerprint']!=b.digest(data['first']):
            raise ValueError('Ranked interpretations changed')
        by_id={x['id']:x for x in ratings['items']}
        bank=states[t]['split']
        if data['fingerprint']!=b.digest(bank) or data['baseline']!=b.digest(source):
            raise ValueError('Inconsistent input')
        topics=dict(topic=t,existing=len(row['groups']['separated']),fingerprint=data['fingerprint'])
        for arm in ('first','revised'):
            rows=[]
            for item,expected in zip(data[arm],states[t]['jobs'],strict=True):
                if any(item[k]!=v for k,v in expected.items()):
                    raise ValueError('Evidence changed')
                row=safe_export(bank,item)
                if arm=='first':
                    grade=by_id[item['id']]
                    row.update(action=grade['action'],assessment=grade['vote'])
                rows.append(row)
            rows.sort(key=priority,reverse=True)
            if arm=='first':
                order={'standout hypothesis':0,'useful hypothesis':1,'keep original':2,'research only':3}
                rows.sort(key=lambda x:order[x['action']])
            topics[arm]=rows
        results.append(topics)
        for path in (folder/'calls').glob('*.json'):
            call=b.read(path)
            costs.update(requests=1,estimatedUSD=price(call['usage'])/1e8,apiSeconds=call['seconds'])
    report=dict(scope='Research hypotheses only. No changes to original speaker facts or evidence confidence.',
                baseline=str(first.REFERENCE),costs={k:round(v,10) for k,v in costs.items()},topics=results)
    for arm in ('first','revised'):
        report[arm]=stats([item for t in results for item in t[arm]])
    report['recommendations']=dict(Counter(item['action'] for t in results for item in t['first']))
    save(OUTPUT/'comparison.json',report)
    print(report['costs'],report['first'],report['revised'])


if __name__=='__main__':
    run()
