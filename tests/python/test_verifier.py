"""Independent tests of the three-stage comparison verifier, without model calls."""
import json

import pytest

from collector import reasoning as rf
from collector import verifier as v
from collector import verifier_benchmark as bench


def example():
    sample={'AA0':'Members can collect parcels from a locker after hours.',
            'BB1':'A neighbour can accept and hold your parcel.'}
    draft={'question':'How do people receive parcels while away?'}
    records={}
    for i,(key,excerpt) in enumerate(sample.items()):
        draft[('left','right')[i]]=dict(id=key,quote=excerpt,fact=excerpt,reply=i)
        records[key]=dict(url=f'https://example.org/{key}',subject='delivery',market=key[:2],index=i,
                          text='Parcel delivery question' if i else excerpt,
                          comments=[excerpt] if i else [])
    return records,sample,draft


@pytest.mark.parametrize('veto',[None,'left','right','comparable','interesting'])
def test_blind_contexts_and_any_failed_vote_blocks_output(monkeypatch,veto):
    records,pool,draft=example()
    calls=[]
    def infer(stage,prompt,schema,limit):
        fields=json.loads(prompt.split('\n')[-1])
        name=['left','right','comparable','interesting'][len(calls)]
        calls.append(stage)
        assert 'AA0' not in prompt and 'BB1' not in prompt
        if name in ('left','right'):
            assert stage=='verify_support'
            assert fields==dict(passage=draft[name]['quote'],claim=draft[name]['fact'])
        else:
            assert stage=='verify_'+name
            assert fields==dict(question=draft['question'],first=draft['left']['fact'],second=draft['right']['fact'])
        return dict(yes=name!=veto)
    monkeypatch.setattr(rf,'infer',infer)
    trial=rf.evaluate(records,'delivery',pool,draft,split=True)
    assert len(calls)==4
    assert trial['rejection']==('failed: '+veto if veto else None)
    card=rf.public_card('delivery',trial,records)
    assert (card is None)==bool(veto)
    if card:
        assert card['evidence'][1]['reply']


@pytest.mark.parametrize('problem',['wrong parent','wrong reply','negative','no quote','wrong subject','same market'])
def test_source_identity_is_checked_before_classification(monkeypatch,problem):
    records,pool,draft=example()
    if problem=='wrong parent':
        records['AA0']['text']='Another article'
    elif problem=='wrong reply':
        records['BB1']['comments']=[]
    elif problem=='negative':
        draft['right']['reply']=-1
    elif problem=='no quote':
        draft['left'].pop('quote')
    elif problem=='wrong subject':
        records['AA0']['subject']='different'
    else:
        records['AA0']['market']='BB'
    monkeypatch.setattr(rf,'infer',lambda *a,**kw:pytest.fail('should have been rejected'))
    assert rf.evaluate(records,'delivery',pool,draft,split=True)['rejection']


@pytest.mark.parametrize('answer',[None,{},dict(yes=1),dict(yes='false')])
def test_invalid_answers_cannot_pass(answer):
    with pytest.raises(ValueError):
        v.classify('support',dict(passage='A sentence',claim='A sentence'),lambda *a,**kw:answer)


def test_benchmark_independence_and_scoring(tmp_path):
    rows=json.loads(bench.FIXTURES.read_text())
    def fake(stage,prompt,schema,limit):
        fields=json.loads(prompt.split('\n')[-1])
        assert not set(fields).intersection({'expected','id','set'})
        return {'yes':True}
    for split in ('development','holdout'):
        output=bench.benchmark(split,fake,tmp_path/'report.json')
        for name,cases in rows.items():
            assert len({c['id'] for c in cases})==len(cases)
            assert len({c.get('passage',c.get('question')) for c in cases})==len(cases)
            n=sum(c['set']==split for c in cases)
            assert output['stages'][name]['score']==dict(n=n,correct=n//2,tp=n//2,tn=0,fp=n//2,fn=0)
