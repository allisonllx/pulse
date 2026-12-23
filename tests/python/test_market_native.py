import json
from unittest.mock import Mock

import httpx
import pytest

from collector import market_native as native, market_tools as tools
from collector.market_native_eval import retrieval_tools


def sample():
    def passage(m,n,j,text):
        return dict(market=m,url=f'https://example.com/{n}',passage=j,text=text,discussion=True,subject='travel')
    ps = {'SG1':passage('SG',1,0,'Is this free? I pay a fee.'),
          'JP2':passage('JP',2,0,'I pay a fee.'),
          'JP3':passage('JP',2,1,'I pay a FEE too.'),
          'JP4':passage('JP',3,0,'I ride for free.'),
          'TH1':passage('TH',4,0,'無料です。')}
    return dict(bank=dict(passages=ps),anchors={'SG1':dict(fact='Asked about fees')},
                history=[],seen=set(),tried=set(),baseline=dict(leads=[]),leads=[])


def call(name='search_keyword',**kwargs):
    return dict(type='function_call',name=name,call_id='call-1',
                arguments=json.dumps(dict(anchor='SG1',**kwargs)))


def test_keyword_is_literal_casefolded_and_multilingual():
    ps=sample()['bank']['passages']
    keys,stats=tools.search_keyword(ps,['ＦＥＥ','無料'])
    assert set(keys)=={'SG1','JP2','JP3','TH1'}
    assert stats['literalMatchingThreads']['JP']==1
    assert tools.search_keyword(ps,['.*'])[0]==[]


def test_known_source_only_and_separate_speakers():
    s=sample()
    with pytest.raises(ValueError):
        tools.parse(call('read_source',id='JP3'),s)
    s['history']=[dict(results=[dict(returned=['JP3'])])]
    action=tools.parse(call('read_source',id='JP3'),s)
    result=tools.execute(None,s,action,{})
    assert result['returned']==['JP2','JP3']
    ps=s['bank']['passages']
    assert tools.source(ps['JP3'])['reply']=='I pay a FEE too.'
    assert tools.source(ps['SG1'])==dict(possibleQuestion='Is this free?',remainingExcerpt='I pay a fee.')


def test_compare_balances_markets_and_counts_only_quoted_evidence():
    s=sample()
    ps=s['bank']['passages']
    scores=dict.fromkeys(ps,1)
    keys=tools.compare_markets(ps,scores)
    assert keys==['SG1','JP2','JP4','TH1']
    votes=[dict(id='JP2',stance='support',quote='I pay a fee'),
           dict(id='JP2',stance='support',quote='I pay a fee'),
           dict(id='JP4',stance='oppose',quote='I ride for free'),
           dict(id='SG1',stance='support',quote='invented text'),
           dict(id='JP3',stance='support',quote='I pay a FEE')]
    model=Mock(return_value=dict(matches=votes))
    action=tools.parse(call('count_evidence',claim='Pays a fee'),s)
    output=tools.execute(model,s,action,scores)
    assert output['summary']['matchingIds']==dict(support=['JP2'],oppose=['JP4'])
    assert output['summary']['screened']['JP']==2
    assert 'SG1' not in output['ids']
    votes.append(dict(id='JP2',stance='oppose',quote='I pay a fee'))
    assert not tools.count_evidence(model,ps,keys,'Pays a fee')['matchingIds']['support']


@pytest.mark.parametrize('bad',[call('download',url='bad'),call('search_keyword',terms=[]),
                                call('search',query=' '),call('read_source',id='../secret')])
def test_bad_calls_rejected(bad):
    with pytest.raises(ValueError):
        tools.parse(bad,sample())


def test_native_call_round_trip_and_cache(tmp_path,monkeypatch):
    s=sample()
    sent=[]
    def handle(request):
        data=json.loads(request.content)
        sent.append(data)
        assert data['store'] is False and data['model']=='gpt-6-luna'
        assert len(data['tools'])==6 and all(t['strict'] for t in data['tools'])
        if len(sent)==1:
            output=[call(terms=['fee'])]
        else:
            assert data['tool_choice']=='none'
            invocation,result=data['input'][1:3]
            assert invocation['type']=='function_call' and result['type']=='function_call_output'
            assert invocation['call_id']==result['call_id']=='call-1'
            assert set(json.loads(result['output'])['eligible'])=={'JP2','JP3'}
            output=[dict(type='message',content=[dict(type='output_text',text='{"pairs":[]}')])]
        return httpx.Response(200,json=dict(status='completed',model=data['model'],output=output,
             usage=dict(input_tokens=1,output_tokens=1,output_tokens_details=dict(reasoning_tokens=0))))
    monkeypatch.setenv('OPENAI_API_KEY','mock')
    with httpx.Client(transport=httpx.MockTransport(handle)) as client:
        for live in (True,False):
            model=native.NativeModel(client,tmp_path,live)
            s=sample()
            assert native.plan(model,s)
            assert native.select(model,s,{})==[]
        assert len(sent)==2


def test_budget_and_cache_misses_fail_before_request(tmp_path):
    model=native.NativeModel(Mock(),tmp_path,False)
    with pytest.raises(RuntimeError,match='cache'):
        native.plan(model,sample())
    model.live=True
    model.spent=native.luna.LIMIT
    with pytest.raises(RuntimeError,match='limit'):
        native.plan(model,sample())
    model.client.post.assert_not_called()


def test_excess_and_duplicate_calls_get_limit_results():
    s=sample()
    model=Mock()
    model.request.return_value=[dict(call(terms=[term]),call_id=str(i))
                                for i,term in enumerate(('fee','fee','pay','free'))]
    assert native.plan(model,s)
    assert [bool(a) for a in s['native']['jobs']]==[True,False,True,False]
    outputs=native.followup(s,[None]*4)
    assert [x['call_id'] for x in outputs if x.get('type')=='function_call_output']==['0','1','2','3']


def test_provenance_distinguishes_different_speakers_on_one_url():
    bank=sample()['bank']
    turn=dict(results=[dict(name='search',anchor='SG1',ids=['JP2']),
                       dict(name='read_source',anchor='SG1',ids=['JP3'])])
    lead=dict(left=bank['passages']['SG1'],right=bank['passages']['JP3'])
    assert retrieval_tools(turn,bank,lead)==['read_source']
