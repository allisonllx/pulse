import json
from unittest.mock import Mock

import httpx
import pytest

from collector import interpret_sol as sol, interpret_compare as compare
from collector import interpret_questions as questions


def test_standard_cache_pricing_and_unknown_rates():
    usage=dict(input_tokens=100,output_tokens=4,input_tokens_details=dict(cached_tokens=5,
               cache_write_tokens=7,cache_write_tokens_details=dict(ttl_30m_tokens=4,ttl_12h_tokens=3)))
    assert sol.price(usage)==88*200+5*10+4*250+3*500+4*1000
    usage['input_tokens_details']['cache_write_tokens']=10
    with pytest.raises(ValueError):
        sol.price(usage)


def test_only_frozen_generation_is_billable_and_cache_replays(tmp_path,monkeypatch):
    sent=[]
    def handle(request):
        body=json.loads(request.content)
        sent.append(body)
        assert body['model']=='gpt-6.2-sol' and body['store'] is False
        assert body['reasoning']=={'effort':'low'}
        return httpx.Response(200,json=dict(model=body['model'],status='completed',
                usage=dict(input_tokens=20,output_tokens=10),
                output=[dict(type='message',content=[dict(type='output_text',text='{"sample":true}')])]))
    monkeypatch.setenv('OPENAI_API_KEY','mock')
    with httpx.Client(transport=httpx.MockTransport(handle)) as client:
        args=('discover',sol.original.GENERATE+'{}',{},620)
        model=sol.Generator(client,False,tmp_path)
        with pytest.raises(RuntimeError,match='cache'):
            model(*args)
        model.live=True
        with pytest.raises(ValueError,match='restricted'):
            model('verify',args[1],{},620)
        with pytest.raises(ValueError,match='restricted'):
            model('discover','other',{},620)
        assert model(*args)=={'sample':True}
        offline=sol.Generator(client,False,tmp_path)
        assert offline(*args)=={'sample':True} and len(sent)==1
        assert offline.spent==model.spent==14000


def test_budget_reserves_output_and_framing_before_call(tmp_path):
    client=Mock()
    model=sol.Generator(client,True,tmp_path)
    model.spent=sol.LIMIT-100
    with pytest.raises(RuntimeError,match='limit'):
        model('discover',sol.original.GENERATE,{},620)
    client.post.assert_not_called()


def test_duel_excludes_labels_scores_and_queries_and_reverses():
    bank=dict(passages={k:dict(text='A comment',segment='reply',subject='bikes') for k in ('a','b')})
    def job(question):
        theory=dict(hypothesis='Maybe',prediction='Could rise',query='hidden query')
        return dict(id='private id',refs=['a','b'],observations={s:dict(voice='request',answer='Which bike?')
                    for s in ('left','right')},draft=dict(question=question,test='Try',limitation='Unknown',
                    primary=theory,alternative=theory))
    model=Mock(return_value=dict(A={},B={},winner='B',reason='ok'))
    for reverse,first,winner in ((False,'one','sol'),(True,'two','luna')):
        vote=compare.duel(model,bank,job('one'),job('two'),reverse)
        prompt=model.call_args.args[1].removeprefix(compare.DUEL)
        assert json.loads(prompt)['A']['question']==first
        assert 'private id' not in prompt and 'hidden query' not in prompt
        assert vote['winner']==winner


def test_verdict_needs_both_orders_and_evidence():
    valid=dict(status='eligible')
    grade=dict(grounded=True,discriminating=True)
    vote=dict(winner='sol',sol=grade)
    assert compare.verdict([vote,vote],valid,valid)=='sol'
    assert compare.verdict([vote,dict(vote,winner='luna')],valid,valid)=='order split'
    assert compare.verdict([vote,vote],valid,dict(status='source review'))=='failed checks'
    assert compare.verdict([vote,dict(vote,sol=dict(grade,grounded=False))],valid,valid)=='failed checks'
    with pytest.raises(ValueError):
        compare.verdict([vote],valid,valid)


def test_question_duel_scores_both_models_symmetrically(monkeypatch):
    a=dict(draft=dict(question='From Luna?'))
    c=dict(draft=dict(question='From Sol?'),scope='matched')
    def ballot(model,bank,item,reverse):
        assert item['baseline']=='From Luna?' and item['draft']['question']=='From Sol?'
        return dict(winner='baseline',baseline=dict(grounded=not reverse),new=dict(grounded=True),note='')
    monkeypatch.setattr(questions.evaluation,'ballot',ballot)
    result=questions.compare(None,None,a,dict(c,id='1'))
    assert result['winner']=='grounding disputed'
    assert result['votes'][1]['winner']=='luna'
    with pytest.raises(ValueError):
        questions.compare(None,None,a,dict(c,scope='research only'))
