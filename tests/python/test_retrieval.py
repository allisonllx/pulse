"""Cross-market retrieval must stay inside the evidence and inference budgets."""
import pytest

from collector import reasoning as rf, retrieval
from collector import luna_benchmark as luna


def test_joint_ranking_saves_the_only_good_counterpart():
    records = {}
    parts = []
    for i, market in enumerate(['A','B','C','D','E','F','G','H','I','J']):
        key = f'{market}1'
        row = dict(url=key, market=market, subject='repair',
                   text=f'{key} offers service after hours with an appointment.',comments=[])
        records[key] = row
        parts.append(dict(key=key, comment=0, text=row['text']))
    scores = dict(optionA=[10,9]+[0]*8,optionB=[10]+[0]*9,decision=list(range(10)))
    pool = retrieval.select_pairs(records,'repair',parts,scores)
    assert list(pool)[:2] == ['B1.0','A1.0']
    assert len(pool) == 8
    assert [e['probe'] for e in pool.values()].count('decision') == 2
    assert list(pool)[4:6] == ['J1.0','I1.0']


def test_answer_queries_both_used_and_replies_stay_bound(monkeypatch):
    np = pytest.importorskip('numpy')
    axis = dict(decision='How is it fixed?',optionA='loan',optionB='home')
    records = {}
    parts = []
    for i, market in enumerate(['JP','JP','JP','TH','SG','KR']):
        key = f'{market}{i}'
        text = f'An example service which offers repairs to bicycles {key}'
        row = dict(url='same' if i in (0,4) else key, market=market,
                   subject='cars' if i==5 else 'bikes',text=text,comments=[])
        records[key] = row
        parts.append(dict(key=key, comment=0, text=text))
    records['JP0']['comments'] = ['A free loan bicycle is available from our office.'*8]
    parts.append(dict(key='JP0',comment=1,text=records['JP0']['comments'][0]))
    monkeypatch.setattr(rf.sem,'units',lambda _:parts)
    def embed(texts):
        if len(texts)==4:
            assert texts==[axis['decision'],'bikes','loan','home']
            return np.array([[0,0],[0,0],[1,0],[0,1]])
        return np.array([[0,0],[0,0],[0,0],[0,1],[0,0],[1,1],[1,0]])
    monkeypatch.setattr(rf.sem,'embed',embed)
    pool = retrieval.paired_pool(records,'bikes',axis)
    assert list(pool)[:2] == ['JP0.1','TH3.0']
    assert pool['JP0.1']['text'] == records['JP0']['comments'][0][:240]
    assert len(pool)==3 and list(pool)[2]=='JP1.0'
    assert retrieval.paired_pool(records,'nonexistent',axis)=={}


def test_changed_baseline_never_sends_live_queries(tmp_path,monkeypatch):
    monkeypatch.setattr(rf,'ROOT',tmp_path)
    monkeypatch.setattr(rf,'corpus',lambda *_:({}, {'A':dict(subject='bikes')}))
    backend = luna.Luna(None,live=True)
    folder = tmp_path/'batch'/rf.model_label('split',backend.model)/rf.sem.digest(['bikes'])[:12]
    rf.save(folder/'verified.json',{'bikes':dict(input='changed',axis={})})
    def plan(_):
        assert not backend.live
        return {'bikes':{}}
    monkeypatch.setattr(rf,'axes',plan)
    with pytest.raises(ValueError,match='Baseline'):
        luna.run(backend,['example'],'batch',variant='paired')
    assert backend.live and not backend.spent
    assert rf.BENCHMARK_BACKEND.get() is None and rf.ACTIVE_MODEL.get()==rf.MODEL


def test_selector_only_permits_distinct_markets_and_links(monkeypatch):
    rows = {'A':dict(market='JP',url='1'),'B':dict(market='JP',url='2'),
            'C':dict(market='TH',url='1')}
    pool = {k+'.0':dict(id=k,reply=0,text='Sample '+k) for k in rows}
    def infer(stage,prompt,schema,limit):
        assert stage=='cross_market'
        assert schema['properties']['pair']['enum']==['B.0|C.0','NONE']
        return dict(pair='B.0|C.0',question='How do bikes get home?',first='truck',second='train')
    monkeypatch.setattr(rf,'infer',infer)
    pair = rf.select_cross_market('bikes',dict(decision='Travel?'),pool,rows)
    assert pair['left']==dict(id='B.0',fact='truck',quote='Sample B')
    assert pair['right']['quote']=='Sample C'
    assert rf.select_cross_market('bikes',{},dict(list(pool.items())[:2]),rows) is None


def test_scout_delays_dedup_but_final_pool_has_unique_threads_and_market_caps():
    rows = {str(i):dict(market=str(i//2),url=str(i)) for i in range(10)}
    rows['4']['url']='0'
    pool = {f'{i}.0':dict(id=str(i),text='passage '+str(i),reply=0) for i in range(10)}
    pool['0.1']=dict(id='0',text='a reply',reply=1)
    def scout(stage,prompt,schema,limit):
        assert '0.0' in prompt and '0.1' in prompt and stage=='rerank'
        return dict(pairs=[dict(a='0.0',b='1.0'), dict(a='0.1',b='2.0'),
                           dict(a='4.0',b='6.0')])
    chosen = retrieval.shortlist_pairs(rows,'bikes',pool,scout)
    assert list(chosen)[:2]==['0.1','2.0']
    assert len(chosen)==8 and '0.0' not in chosen and '4.0' not in chosen


def test_restate_isolated_failed_claim_and_recheck_every_vote(monkeypatch):
    rows = {}
    selection = dict(question='How can riders get home?')
    pool = {}
    for side,key,fact in [('left','A','The bike works every day.'),('right','B','Borrow a scooter.')]:
        text = 'A rider borrowed a bike.' if key=='A' else 'Borrow a scooter.'
        rows[key] = dict(text=text,market=key,url=key,comments=[],subject='travel')
        pool[key] = dict(text=text,id=key,reply=0)
        selection[side] = dict(id=key,fact=fact,quote=text)
    entry = dict(selection=selection,pool=pool,input='hash',axis={},retrievalSeconds=0,
                 votes=dict(left=False,right=True,comparable=True,interesting=True),rejection='failed: left')
    calls = []
    def infer(stage,prompt,schema,limit):
        calls.append(stage)
        if stage=='restate':
            assert 'A rider borrowed a bike.' in prompt
            assert 'every day' not in prompt and 'scooter' not in prompt
            return dict(fact='A rider borrowed a bike.')
        return dict(yes=stage!='verify_interesting')
    monkeypatch.setattr(rf,'infer',infer)
    result = rf.restate_claims(entry,rows,'travel')
    assert calls==['restate','verify_support','verify_support','verify_comparable','verify_interesting']
    assert result['beforeRewrite']['selection']['left']['fact']=='The bike works every day.'
    assert result['selection']['left']['fact']=='A rider borrowed a bike.'
    assert result['selection']['right']==entry['selection']['right']
    assert result['rejection']=='failed: interesting'
    assert rf.restate_claims(result,rows,'travel') is result
    assert len(calls)==5
