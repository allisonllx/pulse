"""Small offline tests with invented topics, no cached model or Monid calls."""
from copy import deepcopy
import json
import pytest

from collector import reasoning as rf


def data():
    sample = {
        'TH0':'A repair shop lends a bicycle for 2 days with each service.',
        'JP1':'A repair shop comes to the owner to fix the bicycle on site.',
        'JP2':'Local repair classes for fixing a bicycle at home.',
        'TH1':'View the bicycle hire schedule and learn about our club.',
    }
    records = {k:dict(subject='bikes',market=k[:2],index=int(k[2:]),source='web',
                      url='https://example.org/'+k,comments=[],text=v) for k,v in sample.items()}
    pair = dict(left=dict(id='TH0',fact='Loan of a bicycle for 2 days'),
                right=dict(id='JP1',fact='Repairs at the owner’s location'),
                question='Who needs to travel for a repair?')
    return records,sample,pair


def test_planner_receives_no_old_keyword_labels_or_prior_reviews(monkeypatch):
    records,sample,pair = data()
    records['TH0']['baseline'] = ['forbidden']
    def planner(stage,prompt,schema,limit):
        assert stage == 'plan_batch' and 'forbidden' not in prompt
        assert sample['JP1'] in prompt
        return [dict(a='TH0',actionA=pair['left']['fact'],b='JP1',actionB=pair['right']['fact'],
                     question=pair['question'])]
    monkeypatch.setattr(rf,'infer',planner)
    output = rf.plan_samples({'bikes':records})
    assert output['bikes']['draft']==pair


@pytest.mark.parametrize('mistake',['number','wrong id','market','subject','link','copy','quote','handle'])
def test_invalid_sources_never_reach_retrieval(monkeypatch,mistake):
    records,sample,pair=data()
    if mistake=='number':
        pair['left']['fact']='Loan for 3 days'
    if mistake=='wrong id':
        pair['left']['id']='XX999'
    if mistake=='market':
        records['TH0']['market']='JP'
    if mistake=='subject':
        records['TH0']['subject']='other'
    if mistake=='link':
        records['JP1']['url']=records['TH0']['url']
    if mistake=='copy':
        sample['JP1']=sample['TH0']
    if mistake=='quote':
        pair['left']['quote']='free for an entire week'
    if mistake=='handle':
        pair['left']['fact']='Ask @me for details'
    monkeypatch.setattr(rf,'lookup',lambda *_:pytest.fail('retrieval should be skipped'))
    trail=rf.evidence_test(records,'bikes',dict(sample=sample,draft=pair))
    assert trail['rejection']
    assert rf.public_card('bikes',trail,records) is None


def test_contrastive_retrieval_checks_source_swaps(monkeypatch):
    np=pytest.importorskip('numpy')
    records,sample,pair=data()
    def encode(texts):
        return np.asarray([[1.,0.] if 'bicycle for' in s else [0.,1.] for s in texts])
    monkeypatch.setattr(rf.sem,'embed',encode)
    trail=rf.evidence_test(records,'bikes',dict(sample=sample,draft=pair))
    assert not trail['rejection']
    assert {c['other']['id'] for c in trail['checks']}=={'TH1','JP2'}
    pair['left']['fact'],pair['right']['fact']='Repairs close to home','Loan of a bicycle for a while'
    assert rf.evidence_test(records,'bikes',dict(sample=sample,draft=pair))['rejection']=='source swap'


def test_blind_verification_rejects_unknown_and_keeps_passages_private(monkeypatch):
    records,sample,pair=data()
    plans={'bikes':dict(sample=sample)}
    trail=dict(draft=pair,rejection=None)
    def judge(stage,prompt,schema,limit):
        assert stage=='verify_batch' and 'TH0' not in prompt
        tasks=json.loads(prompt[prompt.index('[{'):])
        return [next(k for k in ('A','B') if t[k]==sample[pair[side]['id']])
                for t,side in zip(tasks,('left','right'))]
    monkeypatch.setattr(rf,'infer',judge)
    checked={'bikes':deepcopy(trail)}
    rf.verify_batch(plans,{'bikes':records},checked)
    card=rf.public_card('bikes',checked['bikes'],records)
    assert len(card['evidence'])==2 and sample['JP1'] not in json.dumps(card)
    monkeypatch.setattr(rf,'infer',lambda *args,**kwargs:['X','X'])
    rf.verify_batch(plans,{'bikes':records},checked)
    assert checked['bikes']['rejection']=='blind source check'


def test_locked_planner_limits_ids_per_subject(monkeypatch):
    records,sample,pair=data()
    def planner(stage,prompt,schema,limit):
        assert stage=='constrained'
        fields=schema['properties']['bikes']['properties']
        for field in ('source1','source2'):
            assert set(fields[field]['enum'])==set(sample)
        return {'bikes':dict(source1='TH0',detail1=pair['left']['fact'],source2='JP1',
                             detail2=pair['right']['fact'],question=pair['question'])}
    monkeypatch.setattr(rf,'infer',planner)
    assert rf.plan_samples({'bikes':records},locked=True)['bikes']['draft']==pair


def test_same_payload_reused_without_network(monkeypatch,tmp_path):
    monkeypatch.setattr(rf,'ROOT',tmp_path)
    requests=[]
    class Fake:
        def __init__(self,**options):
            assert not options['trust_env']
        def __enter__(self):
            return self
        def __exit__(self,*args):
            pass
        def post(self,url,json):
            assert url=='http://127.0.0.1:11434/api/generate'
            requests.append(json)
            return self
        def raise_for_status(self):
            return self
        def json(self):
            return dict(response='[]')
    monkeypatch.setattr(rf.httpx,'Client',Fake)
    for _ in range(2):
        assert rf.sketch('bikes',data()[1])==[]
    assert len(requests)==1 and requests[0]['model']=='qwen3.5:9b'


def test_decision_search_includes_replies_and_separates_subjects(monkeypatch):
    np=pytest.importorskip('numpy')
    records,sample,pair=data()
    records['JP2']['subject']='other'
    records['TH0']['comments']=['A spare bicycle while yours is repaired.']
    def encode(texts):
        return np.array([[1.,0.] if 'spare' in s else [0.,1.] for s in texts])
    monkeypatch.setattr(rf.sem,'embed',encode)
    pool=rf.options(records,'bikes',dict(optionA='spare',optionB='visit'))
    assert 'TH0.1' in pool and 'JP2.0' not in pool
    pair['left'].update(id='TH0.1',quote='A spare bicycle',fact='A spare bicycle during repairs')
    pair['right'].update(id='JP1.0',quote='fix the bicycle on site')
    proposal=rf.resolve_pair(pair,pool)
    assert proposal['draft']['left']['reply']==1
    assert not rf.admissible(proposal['draft'],proposal['sample'],records,'bikes')
    pair['left']['id']='NONE'
    assert rf.resolve_pair(pair,pool) is None


def test_decision_run_rejects_wrong_source_and_weak_comparison(monkeypatch,tmp_path):
    records,sample,pair=data()
    stages=[]
    def mock(stage,prompt,schema,limit):
        stages.append(stage)
        if stage=='axes':
            return {'bikes':dict(decision='How to repair?',optionA='loan',optionB='home')}
        if stage=='select_pair':
            return dict(left=dict(id='TH0.0',quote='a bicycle for 2 days',fact=pair['left']['fact']),
                        right=dict(id='JP1.0',quote='to fix the bicycle',fact=pair['right']['fact']),
                        question=pair['question'])
        tasks=json.loads(prompt.split('stereotypes.\n')[1].split('\nQuestion:')[0])
        answers={}
        for i,(key,side) in enumerate([('first','left'),('second','right')]):
            passage=sample[pair[side]['id']]
            answers[key]=dict(support='A' if tasks[i]['A']==passage else 'B',span=passage)
        return dict(answers,contrast='generic')
    monkeypatch.setattr(rf,'infer',mock)
    np=pytest.importorskip('numpy')
    monkeypatch.setattr(rf.sem,'embed',lambda texts:np.ones((len(texts),2)))
    monkeypatch.setattr(rf,'options',lambda *args:{k+'.0':dict(id=k,reply=0,text=v) for k,v in sample.items()})
    trial=rf.investigate({'bikes':records},tmp_path)['bikes']
    assert stages==['axes','select_pair','judge']
    assert trial['rejection']=='weak or misleading question'
    trial['answers']['first']['support']='neither'
    assert rf.decision(trial['tasks'],trial['answers'],trial['checks'],sample)=='unsupported or wrong source'


@pytest.mark.parametrize('source,quote,ok',[
    ('The rider’s bike needs repairs.',"rider's bike needs",True),
    ('自転車 レンタル受付','自転車レンタル',True),
    ('Two bikes for a week','Two bikes a week',False),
    ('この自転車は無料ではない','この自転車は無料です',False),
    ('Loan for 20 days','Loan for 2 days',False),
])
def test_typography_repair_requires_contiguous_original_text(source,quote,ok):
    recovered=rf.copied_span(quote,source)
    assert rf.exact(recovered,source)==ok


def test_question_retrieval_and_refined_selection_stay_in_one_topic(monkeypatch):
    np=pytest.importorskip('numpy')
    records,sample,pair=data()
    records['TH1']['subject']='other'
    records['JP2']['url']=records['JP1']['url']
    axis=dict(decision=pair['question'])
    monkeypatch.setattr(rf.sem,'embed',lambda texts:np.ones((len(texts),2)))
    pool=rf.focused_pool(records,'bikes',axis)
    assert set(pool)=={'TH0.0','JP1.0'}
    def choose(stage,prompt,schema,limit):
        assert stage=='refine' and 'TH1' not in prompt
        return dict(question=pair['question'],left=dict(id='TH0.0',fact=pair['left']['fact']),
                    right=dict(id='JP1.0',fact=pair['right']['fact']))
    monkeypatch.setattr(rf,'infer',choose)
    selected=rf.refine('bikes',axis,pool)
    assert selected['left']['quote']==sample['TH0']
    assert rf.refine('bikes',axis,{'TH0.0':pool['TH0.0']}) is None


def test_replay_splits_multi_subject_report_and_preserves_existing_insights(tmp_path,monkeypatch):
    records,_,_=data()
    records['JP2']['subject']=records['TH1']['subject']='repairs'
    monkeypatch.setattr(rf,'corpus',lambda *_:({'latest':'example'},records))
    monkeypatch.setattr(rf,'ROOT',tmp_path/'private')
    monkeypatch.setattr(rf,'PUBLIC',tmp_path/'public'/'research')
    old=tmp_path/'public'/'insights'/'travel.json'
    old.parent.mkdir(parents=True)
    old.write_text('original')
    def check(corpora,folder,focused,typography):
        assert focused and not typography
        assert set(corpora['repairs'])=={'JP2','TH1'}
        assert set(corpora['bikes'])=={'JP1','TH0'}
        return {name:dict(rejection='no pair') for name in corpora}
    monkeypatch.setattr(rf,'investigate',check)
    rf.batch_run(['travel'],'2026-12-22',publish=True,variant='focused')
    result=json.loads((tmp_path/'public'/'reasoning'/'travel.json').read_text())
    assert result['findings']==[] and result['latest']=='example'
    assert old.read_text()=='original'


def test_thinking_is_explicit_and_does_not_cache_internal_output(tmp_path,monkeypatch):
    monkeypatch.setattr(rf,'ROOT',tmp_path)
    requests=[]
    class Fake:
        def __init__(self,**options): assert not options['trust_env']
        def __enter__(self): return self
        def __exit__(self,*args): pass
        def post(self,url,json):
            assert url=='http://127.0.0.1:11434/api/generate'
            requests.append(json)
            return self
        def raise_for_status(self): return self
        def json(self):
            return dict(response='[]',thinking='private marker' if requests[-1]['think'] else '')
    monkeypatch.setattr(rf.httpx,'Client',Fake)
    rf.sketch('bikes',data()[1])
    token=rf.THINK.set(True)
    try:
        assert rf.run_label('focused')=='focused-thinking'
        for _ in range(2):
            rf.sketch('bikes',data()[1])
    finally:
        rf.THINK.reset(token)
    assert rf.run_label('focused')=='focused'
    assert [q['think'] for q in requests]==[False,True]
    assert requests[0]['prompt']==requests[1]['prompt']
    assert requests[0]['options']['num_predict']<requests[1]['options']['num_predict']
    logs=[p.read_text() for p in (tmp_path/'calls').glob('*.json')]
    assert len(logs)==2 and 'private marker' not in ''.join(logs)
    assert sorted(json.loads(log)['thinkingChars'] for log in logs)==[0,14]


def test_recheck_preserves_draft_order_and_refuses_changed_corpus(tmp_path,monkeypatch):
    records,sample,pair=data()
    selection=deepcopy(pair)
    pool={}
    for side in ('left','right'):
        key=selection[side]['id']
        selection[side]['id']=key+'.0'
        pool[key+'.0']=dict(id=key,text=sample[key],reply=0)
    draft=rf.resolve_pair(selection,pool)['draft']
    checks=[dict(key=pair[side]['id'],claim=pair[side]['fact'],alternative='No loan here.')
            for side in ('left','right')]
    answers=dict(first={'support':'neither'},second={'support':'neither'},contrast='unrelated')
    monkeypatch.setattr(rf,'infer',lambda *a,**k:answers)
    tasks,_=rf.judge(draft,checks,sample)
    old=dict(draft=draft,input=rf.sem.digest(records),checks=checks,selection=selection,
             pool=pool,tasks=tasks,answers=answers,rejection='unsupported or wrong source')
    out=rf.recheck({'bikes':records},{'bikes':old},tmp_path)
    assert out['bikes']['rejection']==old['rejection']
    assert (tmp_path/'rechecked.json').exists() and not (tmp_path/'verified.json').exists()
    old['tasks']=tasks[::-1]
    with pytest.raises(ValueError,match='ordering'):
        rf.recheck({'bikes':records},{'bikes':old},tmp_path)
    records['TH0']['text']='new evidence'
    with pytest.raises(ValueError,match='Input changed'):
        rf.recheck({'bikes':records},{'bikes':old},tmp_path)


def test_budgeted_thinking_reserves_answer_space_without_storing_prefix(tmp_path,monkeypatch):
    monkeypatch.setattr(rf,'ROOT',tmp_path)
    requests=[]
    class Fake:
        def __init__(self,**options): assert not options['trust_env']
        def __enter__(self): return self
        def __exit__(self,*args): pass
        def post(self,url,json):
            assert url=='http://127.0.0.1:11434/api/generate'
            requests.append(json)
            return self
        def raise_for_status(self): return self
        def json(self):
            if requests[-1]['think']:
                return dict(response='',thinking='private marker',done_reason='length',eval_count=256)
            return dict(response='[]',done_reason='stop',eval_count=3)
    monkeypatch.setattr(rf.httpx,'Client',Fake)
    token=rf.THINK.set(True)
    budget=rf.THINK_BUDGET.set(256)
    try:
        assert rf.run_label('focused')=='focused-thinking-256'
        assert rf.sketch('bikes',data()[1])==[]
    finally:
        rf.THINK_BUDGET.reset(budget)
        rf.THINK.reset(token)
    assert len(requests)==2
    first,last=requests
    assert first['think'] and first['options']['num_predict']==256
    assert last['raw'] and last['format']==first['format']
    assert first['prompt'] in last['prompt'] and 'private marker' in last['prompt']
    assert last['options']['num_predict']==200 and not last['think']
    raw=next((tmp_path/'calls').glob('*.json')).read_text()
    assert 'private marker' not in raw and json.loads(raw)['tokens']==259
