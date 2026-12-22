"""Export the cached retrieval comparison, omitting raw excerpts and model traces."""
import json

from . import behaviour_retrieval as exp
from .behaviours import ROOT as PILOT, read, digest
from .luna_benchmark import price


def summarize():
    original = read(PILOT/'agreement.json')['cells']
    edited = read(PILOT/'edit.json')['cells']
    protocol = read(exp.CONFIG)
    if digest(edited)!=protocol['editedCellsDigest']:
        raise ValueError('Edited sample does not match the pilot')
    report = {}
    for name in exp.VARIANTS:
        run = read(exp.ROOT/(name+'.json'))
        if run['variant']!=name or run['cells'].keys()!=original.keys():
            raise ValueError('Variants must cover the same markets')
        retained = {}
        attempts = 0
        for key,cell in run['cells'].items():
            if cell['fingerprint']!=original[key]['fingerprint']:
                raise ValueError('Evidence changed')
            entries = cell['entries']
            leads = {str(i):p for i,p in enumerate(edited[key]['patterns']) if p['status']!='insufficient'}
            if {i:e['seed'] for i,e in entries.items()}!=leads:
                raise ValueError('Initial leads changed')
            actual = [e['accepted'] for e in entries.values() if e['accepted']]
            if name=='baseline' and actual!=original[key]['patterns']:
                raise ValueError('Baseline differs from earlier pipeline')
            for index,entry in entries.items():
                attempts += int('retry' in entry)
                item = entry['accepted']
                if item:
                    retained[key+'/'+index] = dict(claim=item.get('sentence',item['claim']),
                        kind=item['kind'],status=item['status'],revised='retry' in entry,
                        sources=[dict(url=e['url'],channel=e['channel'],arm=e['arm']) for e in item['evidence']])
        usage = {k:v for k,v in run['usage'].items() if k!='cumulativeEstimatedUSD'}
        report[name] = dict(**usage,revisions=attempts,retained=len(retained),leads=retained)
    controls = read(exp.ROOT/'controls.json')['results']
    costs = [read(p) for p in (exp.ROOT/'calls').glob('*.json')]
    return dict(sample={k:dict(threads=v['threads'],replies=v['replies'],fingerprint=v['fingerprint'])
                        for k,v in original.items()},
                variants=report,diagnostics=controls,
                newCalls=len(costs),estimatedNewUSD=sum(price(c['usage']) for c in costs)/1e8,
                newApiSeconds=round(sum(c['seconds'] for c in costs),3))


if __name__=='__main__':
    results = summarize()
    (exp.ROOT/'comparison.json').write_text(json.dumps(results,indent=2,ensure_ascii=False)+'\n')
    print('New calls',results['newCalls'],'estimated USD',results['estimatedNewUSD'])
