"""Diagnostic branch. Once per partial observation, remove unsupported clauses."""
import argparse
import httpx

from . import hypothesis_discovery as h

PROMPT = """Salvage one narrow observation from a draft marked partially supported.
Use only the original text. A heading and an answer can be different voices. Never merge voices.
Keep the same role and a specific detail relevant to the stated subject. Delete excess details
instead of adding assumptions. State only the strongest fact the speaker explicitly reports in
plain English. Preserve uncertainty, do not complete truncated text, and avoid names. A suggestion,
a marketing pitch or somebody else's general advice cannot become a personal action. If no such
fact remains, return an empty string. Never invent a motive or unstated chronological link.
"""


def narrow(model,rows,seed):
    vote = seed['validation']
    if vote['verdict']!='partial' or not vote['anchored'] or vote['role']!=seed['kind']:
        return None
    ref, = seed['evidence']
    row = next(r for r in rows if r['url']==ref['url'])
    data = dict(topic=row['subject'],role=seed['kind'],draft=seed['fact'],
                passage=h.b.passages(row)[ref['passage']])
    fact = h.checks.call(model,'revise',PROMPT,data,h.b.object_schema(fact=h.b.STRING),150)['fact'].strip()
    if not fact or h.b.normalize(fact)==h.b.normalize(seed['fact']):
        return None
    # Same seed and search pool, no regenerated evidence and no recursive retries.
    test = dict(seed,fact=fact,original=seed['fact'])
    h.investigate(model,rows,test)
    return test


def recover(model,topic):
    h.check_lock()
    original = h.b.read(h.ROOT/topic/'results.json')
    sample = h.b.read(h.b.SAMPLE/'sample.json')
    result = {}
    for t,m,rows in h.b.cells(sample,[topic]):
        key = t+'-'+m
        cell = original['cells'][key]
        if h.b.digest(rows)!=cell['fingerprint']:
            raise ValueError('Source sample mismatch')
        corrected = []
        for seed in cell['seeds']:
            test = narrow(model,rows,seed)
            if test:
                corrected.append(test)
                print(key,test['validation']['direct'],test.get('interest',{}).get('tier'),flush=True)
        result[key] = dict(fingerprint=cell['fingerprint'],seeds=corrected)
    return dict(cells=result,original=h.b.digest(original['cells']),usage=model.usage())


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('topic',choices=h.TOPICS)
    parser.add_argument('--live',action='store_true',help='Use the remaining per-topic budget')
    args = parser.parse_args()
    folder = h.ROOT/args.topic
    with httpx.Client(timeout=90,trust_env=False,follow_redirects=False) as client:
        result = recover(h.exp.Model(client,folder/'calls',args.live),args.topic)
    h.save(folder/'recovery.json',result)
    print(result['usage'])
