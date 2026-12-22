"""Model choice must not change the verifier inputs or touch another model's results."""
import json
from functools import partial

import pytest

from collector import reasoning as rf
from collector import verifier_benchmark as bench
from collector import verifier_controls as controls


def test_two_local_models_have_separate_caches_and_identical_settings(monkeypatch,tmp_path):
    requests = []
    class Client:
        def __init__(self, **opts):
            assert not opts['trust_env']
        def __enter__(self): return self
        def __exit__(self, *args): pass
        def post(self,url,json):
            assert url == 'http://127.0.0.1:11434/api/generate'
            requests.append(json)
            return self
        def raise_for_status(self): return self
        def json(self):
            return {'response':'{"yes":true}'}
    monkeypatch.setattr(rf,'ROOT',tmp_path)
    monkeypatch.setattr(rf.httpx,'Client',Client)
    fields = dict(passage='The ferry leaves at dawn.',claim='Departure at dawn.')
    for _ in range(2):
        for model in rf.LOCAL_MODELS:
            assert rf.verifier.classify('support',fields,partial(rf.infer,model=model))
    assert len(requests)==2
    assert requests[0]['model']==rf.MODEL
    assert dict(requests[0],model='gemma4:12b')==requests[1]
    assert not requests[1]['think']
    assert len(list((tmp_path/'calls').glob('*.json')))==2
    with pytest.raises(ValueError):
        rf.infer('test','prompt',{},model='other:cloud')


def test_fixed_controls_use_original_drafts_and_restore_model_on_failure(tmp_path,monkeypatch):
    monkeypatch.setattr(rf,'ROOT',tmp_path)
    fixtures = json.loads(controls.Path('config/verifier/editorial.json').read_text())
    records = {}
    trials = {}
    for case in fixtures:
        s = case['topic']
        pair = dict(question='How do these sample services differ?')
        pool = {}
        records[s] = {}
        for i,field in enumerate(('left','right')):
            key = case[field]['id']
            text = case[field]['fact']
            records[s][key] = dict(text=text,comments=[],subject=s,url=key,market=key[:2])
            pool[key+'.0'] = dict(id=key,reply=0,text=text)
            pair[field] = dict(id=key+'.0',fact=text,quote=text)
        trials[s] = dict(input=rf.sem.digest(records[s]),selection=pair,pool=pool,
                         draft=rf.resolve_pair(pair,pool)['draft'])
    monkeypatch.setattr(rf,'corpus',lambda t,b:({},records[t]))
    original = tmp_path/'batch'/'split'/rf.sem.digest(list(records))[:12]/'verified.json'
    rf.save(original,trials)
    before = original.read_bytes()
    def answer(*args,**kwargs):
        assert rf.ACTIVE_MODEL.get()=='gemma4:12b'
        return dict(yes=True)
    monkeypatch.setattr(rf,'infer',answer)
    result = controls.fixed_comparison('gemma4:12b','batch')
    assert len(result['topics'])==3
    assert original.read_bytes()==before
    assert rf.ACTIVE_MODEL.get()==rf.MODEL
    trials[fixtures[0]['topic']]['draft']['question']='Changed question'
    rf.save(original,trials)
    with pytest.raises(ValueError,match='draft'):
        controls.fixed_comparison('gemma4:12b','batch')
    assert rf.ACTIVE_MODEL.get()==rf.MODEL


def test_benchmark_keeps_requested_model_in_workers(tmp_path):
    def infer(stage,prompt,schema,limit,*,model):
        assert model=='gemma4:12b'
        return {'yes':False}
    result = bench.benchmark('holdout',partial(infer,model='gemma4:12b'),
                              tmp_path/'gemma.json',workers=2,model='gemma4:12b')
    assert result['model']=='gemma4:12b'
    assert sum(r['score']['n'] for r in result['stages'].values())==24
