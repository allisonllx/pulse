"""Within-market semantic retrieval ahead of Luna's existing checks. Offline by default."""
import argparse
from collections import defaultdict
from pathlib import Path
from time import perf_counter

import httpx

from . import behaviours as b
from . import behaviour_checks as checks
from .behaviour_audit import search
from .behaviour_model import Model
from .monid import save

ROOT = b.ROOT/'retrieval'
CONFIG = Path('config/coverage/retrieval-protocol.json')
VARIANTS = ('baseline','retrieval','additive','seeds','independent','context-seeds',
            'context','bounded','challenge','checked')


def pool(hits):
    result = defaultdict(set)
    for item in hits:
        for hit in item['retrieved']:
            result[hit['url']].add(hit['passage'])
    return dict(result)


def verify(model, rows, patterns, retrieved):
    """Keep the original check prompts and original isolated pair."""
    trace = {}
    b.confirm(model,rows,patterns,retrieved=retrieved,trace=trace)
    for i,entry in trace.items():
        seed = patterns[i]
        selected = entry['result']
        entry['seed'] = seed
        entry['newPair'] = bool(selected and {e['url'] for e in selected['evidence']} !=
                                {e['url'] for e in seed['evidence']})
        alone = b.isolate(model,rows,[seed])
        entry['isolated'] = next(iter(alone),None)
        entry['accepted'] = next(iter(b.agreement(alone,[selected] if selected else [])),None)
    return trace


def independent(model,rows,patterns,hits,context):
    active = [(i,p) for i,p in enumerate(patterns) if p['status']!='insufficient']
    if hits and len(active)!=len(hits):
        raise ValueError('Missing retrieval pool')
    entries = {}
    for j,(i,p) in enumerate(active):
        if hits and hits[j]['lead']!=p['claim']:
            raise ValueError('Retrieval does not match lead')
        evidence = hits[j]['retrieved'] if hits else []
        entries[i] = dict(seed=p,**checks.assess(model,rows,p,p['claim'],evidence,context=context))
    return entries


def retry(model,sample,settings,report,*,challenge=False):
    """One optional revision, two local queries, then stop even on failure."""
    if settings['maxRevisions']!=1:
        raise ValueError('Only one revision supported')
    tasks = []
    cells = {}
    for t,m,rows in b.cells(sample,settings['topics']):
        key = t+'-'+m
        cell = report[key]
        leads = []
        cells[key] = dict(fingerprint=cell['fingerprint'],patterns=leads)
        for entry in cell['entries'].values():
            if entry['accepted']:
                continue
            plan = checks.revision(model,rows,entry,challenge=challenge)
            entry['plan'] = plan
            if not plan:
                continue
            tasks.append((key,rows,entry))
            for query in (plan['claim'],plan['counterQuery']):
                leads.append(dict(entry['seed'],claim=query))
    if not tasks:
        return 0
    start = perf_counter()
    hits = search(sample,dict(cells=cells),settings['retrievedPerLead']+settings['counterSearchLimit'])
    seconds = perf_counter()-start
    if len(hits)!=2*len(tasks):
        raise ValueError('Incomplete revision search')
    for (key,rows,entry),positive,negative in zip(tasks,hits[::2],hits[1::2]):
        plan = entry['plan']
        if (positive['cell']!=key or negative['cell']!=key or positive['lead']!=plan['claim']
                or negative['lead']!=plan['counterQuery']):
            raise ValueError('Mismatched revision search')
        selected = positive['retrieved'][:settings['retrievedPerLead']]
        used = {x['url'] for x in selected}
        against = [x for x in negative['retrieved'] if x['url'] not in used][:settings['counterSearchLimit']]
        entry['retry'] = checks.assess(model,rows,entry['seed'],plan['claim'],selected+against,context=True)
        entry['retry']['challengers'] = [x['url'] for x in against]
        entry['accepted'] = entry['retry']['accepted']
        print(key,'revision',entry['retry']['stop'],flush=True)
    return seconds


def trial(model,sample,settings,variant,*,benchmark=True):
    topics = settings['topics']
    edited = b.run(model,sample,topics,'edit')
    if benchmark and b.digest(edited['cells'])!=settings['editedCellsDigest']:
        raise ValueError('Pilot evidence or proposals changed')
    start = perf_counter()
    hits = [] if variant in ('baseline','seeds','context-seeds') else search(sample,edited,settings['retrievedPerLead'])
    search_seconds = perf_counter()-start
    report = {}
    for topic,market,rows in b.cells(sample,topics):
        key = topic+'-'+market
        cell = edited['cells'][key]
        retrieved = None if variant=='baseline' else pool(h for h in hits if h['cell']==key)
        if variant=='additive':
            channels = {e['channel'] for p in cell['patterns'] if p['status']!='insufficient'
                        for e in p['evidence']}
            for row in rows:
                if row['source'] in channels:
                    retrieved.setdefault(row['url'],set())
        if variant in ('seeds','independent','context-seeds','context','bounded','challenge','checked'):
            entries = independent(model,rows,cell['patterns'],[h for h in hits if h['cell']==key],
                                  variant not in ('seeds','independent'))
        else:
            entries = verify(model,rows,cell['patterns'],retrieved)
        report[key] = dict(fingerprint=cell['fingerprint'],entries=entries)
        print(key,len(entries),'leads',sum(bool(e['accepted']) for e in entries.values()),
              'accepted',model.usage()['estimatedUSD'],'USD',flush=True)
    if variant in ('bounded','challenge','checked'):
        search_seconds += retry(model,sample,settings,report,challenge=variant!='bounded')
    if variant=='checked':
        for t,m,rows in b.cells(sample,topics):
            for entry in report[t+'-'+m]['entries'].values():
                if entry['accepted']:
                    entry['candidate'] = entry['accepted']
                    entry['accepted'] = checks.summarize(model,rows,entry['candidate'])
    return dict(variant=variant,cells=report,hits=hits,searchSeconds=round(search_seconds,3),
                usage=model.usage())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--live',action='store_true',help='Permit paid Luna cache misses')
    parser.add_argument('--variant',choices=VARIANTS,default='challenge')
    parser.add_argument('--topics',nargs='+',help='Custom pilot outside the frozen comparison')
    args = parser.parse_args()
    settings = b.read(CONFIG)
    sample = b.read(b.SAMPLE/'sample.json')
    if args.topics:
        if set(args.topics)-{k.split('-')[0] for k in sample['baseline']}:
            parser.error('Unknown topic')
        settings['topics'] = list(dict.fromkeys(args.topics))
    with httpx.Client(timeout=90,trust_env=False,follow_redirects=False) as client:
        model = Model(client,ROOT/'calls',args.live,reuse=b.ROOT/'calls')
        result = trial(model,sample,settings,args.variant,benchmark=not args.topics)
        folder = ROOT/'custom' if args.topics else ROOT
        save(folder/(args.variant+'.json'),result)
        print('Research leads for review')
        for key,cell in result['cells'].items():
            for entry in cell['entries'].values():
                p = entry['accepted']
                if p:
                    print(key,p['kind'],p['status'],p.get('sentence',p['claim']))
                    for source in p['evidence']:
                        print(' ',source['url'],source.get('checkedQuote',source['quote']))
        print(result['usage'])


if __name__=='__main__':
    main()
