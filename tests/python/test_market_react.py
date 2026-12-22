import json
from concurrent.futures import ThreadPoolExecutor
from unittest.mock import Mock

import pytest

from collector import market_react as agent
from collector import market_react_eval as evaluation
from collector import market_react_probe as probe


def state():
    def p(market,n,reply=0):
        return dict(market=market,url=f'https://example.com/{n}',passage=reply,subject='transport',
                    text=f'Personal account {n} speaker {reply}',discussion=True)
    bank=dict(passages={'a':p('SG',1),'b':p('JP',2),'c':p('JP',2,1),'d':p('SG',3),
                        'e':p('TH',4),'f':p('TH',1),'g':p('SG',1,1)})
    return dict(bank=bank,baseline=dict(leads=[],fingerprint='test'),seen=set(),tried=set(),
                anchors={k:dict(fact='I ride a bike',need='transport') for k in ('a','b')},
                history=[],leads=[],stopped=False)


def action(query='transport',thread='none'):
    return dict(anchor='a',query=query,thread=thread)


def test_repeat_actions_stop_and_width_is_bounded():
    s=state()
    assert len(agent.fresh([action(str(i)) for i in range(10)],s,set()))==3
    assert agent.fresh([action('0'),action('0')],s,set())==[]
    assert s['stopped']
    with pytest.raises(ValueError):
        agent.fresh([action(thread='x')],s,set())


def test_inspection_keeps_individual_replies_and_excludes_covered_urls():
    s=state()
    scores=dict.fromkeys(s['bank']['passages'],0.4)
    assert set(agent.retrieve(s,action(),scores))=={'b','c','e'}
    assert agent.retrieve(s,action(thread='b'),scores)==['b','c']
    s['seen'].add(agent.url_pair(s['bank']['passages'],'c','a'))
    assert agent.retrieve(s,action(),scores)==['e']


def test_rejection_sent_to_next_planner_and_no_unrequested_threads():
    s=state()
    s['history']=[dict(results=[dict(action(),ids=['b'])],outcomes=[dict(reason='weak link')])]
    def model(stage,prompt,schema,limit):
        data=json.loads(prompt.removeprefix(agent.PLAN))
        assert data['feedback'][0]['outcomes'][0]['reason']=='weak link'
        assert set(data['lastResults'])=={'b'}
        return dict(actions=[action(thread='b')])
    assert agent.plan(model,s)==[action(thread='b')]


def test_outside_retrieval_and_failed_reviews_do_not_become_leads(monkeypatch):
    s=state()
    s['history']=[dict(results=[dict(action(),ids=['b'])],outcomes=[])]
    model=Mock(return_value=dict(pairs=[dict(a='a',b=k,question='How?') for k in ('e','b')]))
    verify=Mock(return_value=dict(reason='accepted'))
    monkeypatch.setattr(agent.market_pairs,'verify',verify)
    monkeypatch.setattr(agent.market_review,'judge',lambda *args:({},'invalid voice'))
    assert not agent.select(model,s)
    assert verify.call_count==1
    assert not s['seen']
    assert [x['reason'] for x in s['history'][0]['outcomes']]==['outside search','invalid voice']


def test_probe_only_looks_at_other_speakers_and_validated_anchors():
    s=state()
    item=dict(a='a',b='b',question='How?',reason='weak link')
    groups=probe.inspect(s,dict(outcomes=[item,dict(item,reason='accepted')]))
    assert [(x['anchor'],x['ids']) for x in groups]==[('a',['c']),('b',['g'])]
    del s['anchors']['b']
    assert len(probe.inspect(s,dict(outcomes=[item])))==1


def test_loop_terminates_after_three_rounds_or_abstention(monkeypatch,tmp_path):
    states=dict(active=state(),done=state())
    monkeypatch.setattr(agent,'OUTPUT',tmp_path)
    monkeypatch.setattr(agent,'score',lambda states,queries:{
        key:dict.fromkeys(states[key[0]]['bank']['passages'],0.4) for key in queries})
    responses=[]
    for i in range(5):
        responses.extend([dict(actions=[action(str(i))]),dict(pairs=[])])
    models=dict(active=Mock(side_effect=responses),done=Mock(return_value=dict(actions=[])))
    for model in models.values():
        model.usage.return_value=dict(estimatedUSD=0)
    with ThreadPoolExecutor(2) as pool:
        agent.loop(states,models,pool)
    assert len(states['active']['history'])==3
    assert models['active'].call_count==6
    assert models['done'].call_count==1
    assert agent.b.read(tmp_path/'done'/'trace.json')['history']==[]


def test_editorial_pass_is_blind_to_method_and_scores():
    bank=state()['bank']
    def side(k):
        p=bank['passages'][k]
        return dict(market=agent.b.MARKETS[p['market']][0],url=p['url'],passage=0,
                    answer='Rides',voice='experience',flags=['example'])
    lead=dict(question='How?',left=side('a'),right=side('b'),round=3,stage='react',interestScore=2)
    data=evaluation.blind(lead,bank)
    assert set(data)=={'topic','left','right','question'}
    assert set(data['left'])=={'source','voice','answer'}
    assert data['left']['source']==bank['passages']['a']['text']
