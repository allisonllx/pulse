"""Manual positive candidates and wrong-source controls on saved excerpts only."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path

from . import reasoning as rf, verifier


def evaluate_example(case, batch):
    _, records = rf.corpus(case['topic'],batch)
    pool = {}
    draft = dict(question=case['question'])
    for key in ('left','right'):
        side = case[key]
        source = records[side['id']]
        pool[side['id']] = source['text'][:240]
        draft[key] = dict(side,quote=source['text'][:240],reply=0)
    subject = records[draft['left']['id']]['subject']
    result = rf.evaluate(records,subject,pool,draft,split=True)
    if 'votes' not in result:
        raise ValueError(result['rejection'])
    return dict(input=rf.sem.digest(records),votes=result['votes'],rejection=result['rejection'])


def wrong_source(trial,side):
    draft = trial['draft']
    other = 'right' if side=='left' else 'left'
    fields = dict(claim=draft[side]['fact'],passage=draft[other]['quote'])
    return verifier.classify('support',fields,rf.infer)


def controls(batch='2026-12-22'):
    examples = json.loads(Path('config/verifier/editorial.json').read_text())
    directory = rf.ROOT / batch / 'split'
    names = [next(iter(rf.corpus(c['topic'],batch)[1].values()))['subject'] for c in examples]
    path = directory / rf.sem.digest(names)[:12]
    trials = json.loads((path/'verified.json').read_text())
    with ThreadPoolExecutor(max_workers=6) as workers:
        cases = [workers.submit(evaluate_example,case,batch) for case in examples]
        swaps = {s:[workers.submit(wrong_source,trials[s],key) for key in ('left','right')] for s in names}
        out = {}
        for s,future in zip(names,cases,strict=True):
            row = future.result()
            if row['input']!=trials[s]['input']:
                raise ValueError('Evidence changed')
            out[s] = dict(row,swapped=[f.result() for f in swaps[s]])
            print(s,out[s],flush=True)
    rf.save(path/'controls.json',out)
    return out


def fixed_comparison(model, batch='2026-12-22', *, draft_model=rf.MODEL):
    """Score immutable drafts with a selected verifier, without generating new text."""
    backend = rf.BENCHMARK_BACKEND.get()
    allowed = model in rf.LOCAL_MODELS or (backend is not None and model == backend.model)
    if not allowed or draft_model not in rf.LOCAL_MODELS or rf.THINK.get():
        raise ValueError('Choose a configured verifier with thinking disabled')
    examples = json.loads(Path('config/verifier/editorial.json').read_text())
    corpora = {c['topic']:rf.corpus(c['topic'],batch)[1] for c in examples}
    names = [next(iter(records.values()))['subject'] for records in corpora.values()]
    key = rf.sem.digest(names)[:12]
    original = rf.ROOT / batch / rf.model_label('split',draft_model) / key / 'verified.json'
    trials = json.loads(original.read_text())
    for name, records in zip(names,corpora.values(),strict=True):
        if rf.sem.digest(records)!=trials[name]['input']:
            raise ValueError('The recorded evidence has changed')
    token = rf.ACTIVE_MODEL.set(model)
    try:
        result = dict(model=model,draftModel=draft_model,thinking=False,topics={})
        for case,subject in zip(examples,names,strict=True):
            trial = trials[subject]
            pair = rf.resolve_pair(trial['selection'],trial['pool'])
            if not pair and trial.get('rejection')=='no pair' and 'draft' not in trial:
                result['topics'][subject] = dict(input=trial['input'],skipped='no pair')
                continue
            if not pair or pair['draft']!=trial['draft']:
                raise ValueError('Prior draft and selected excerpts differ')
            checked = rf.evaluate(corpora[case['topic']],subject,pair['sample'],pair['draft'],split=True)
            if 'votes' not in checked:
                result['topics'][subject] = dict(input=trial['input'],skipped=checked['rejection'])
                continue
            result['topics'][subject] = dict(input=trial['input'],votes=checked['votes'],
                rejection=checked['rejection'],editorial=evaluate_example(case,batch),
                swapped=[wrong_source(trial,k) for k in ('left','right')])
        # The original example uses both of its factual claims verbatim as evidence.
        fixture = json.loads(Path('config/verifier/benchmark.json').read_text())
        bicycle = next(c for c in fixture['comparable'] if c['id']=='c1')
        draft = dict(question=bicycle['question'],left=dict(id='a',fact=bicycle['first']),
                     right=dict(id='b',fact=bicycle['second']))
        result['bicycle'] = verifier.assess(draft,{'a':bicycle['first'],'b':bicycle['second']},rf.infer)
        rf.save(rf.ROOT/batch/rf.model_label('fixed',draft_model)/key/(model.replace(':','-')+'.json'),result)
        return result
    finally:
        rf.ACTIVE_MODEL.reset(token)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--model',choices=rf.LOCAL_MODELS,help='Recheck the fixed original drafts and all controls')
    parser.add_argument('--draft-model',choices=rf.LOCAL_MODELS,default=rf.MODEL)
    args = parser.parse_args()
    if args.draft_model!=rf.MODEL and not args.model:
        parser.error('--draft-model needs a verifier selected with --model')
    if args.model:
        print(json.dumps(fixed_comparison(args.model,draft_model=args.draft_model),indent=2))
    else:
        controls()
