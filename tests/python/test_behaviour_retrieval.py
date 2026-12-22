import json

import pytest

from collector import behaviours as b
from collector import behaviour_checks as checks
from collector import behaviour_retrieval as exp


def fixture():
    rows = [dict(subject='product',market='AA',url=f'https://example.org/{i}',arm='baseline',
                 source='reddit',comments=[],text=s)
            for i,s in enumerate(['I want more hours','Open hours are listed','Is there late access?'])]
    refs = [dict(url=r['url'],channel=r['source'],passage=0) for r in rows]
    seed = dict(evidence=refs[:2],kind='request',claim='seek longer hours',status='single-channel')
    return rows,seed,refs[2]


def direct(stage,prompt,schema,limit):
    if stage=='support':
        assert 'evidence' in prompt
        text = json.loads(prompt.split(checks.SUPPORT)[1])['evidence']
        role = 'offer' if 'listed' in text else 'request'
        return dict(quote=text,role=role,fact=text,verdict='direct')
    assert stage=='entail'
    return dict(specific=True,first=True,second=True,sameRole=True,
                a='I want more hours',b='Is there late access?')


def test_retrieval_replaces_offer_and_preserves_anchor():
    rows,seed,hit = fixture()
    assert not checks.assess(direct,rows,seed,seed['claim'],[],context=True)['accepted']
    lead = checks.assess(direct,rows,seed,seed['claim'],[hit,hit],context=True)
    assert len(lead['observations'])==3
    assert [e['url'] for e in lead['accepted']['evidence']]==[rows[0]['url'],hit['url']]
    assert lead['accepted']['status']=='single-channel'
    with pytest.raises(ValueError,match='Only rejected'):
        checks.revision(None,rows,lead)


@pytest.mark.parametrize('field,wrong',[('specific',False),('first',False),('sameRole',False),
                                        ('second',False),('b','fabricated passage'),('a','hours')])
def test_no_bypass_of_final_checks(field,wrong):
    rows,seed,hit = fixture()
    def model(stage,*args):
        vote = direct(stage,*args)
        if stage=='entail':
            vote[field]=wrong
        return vote
    assert not checks.assess(model,rows,seed,seed['claim'],[hit],context=True)['accepted']


def test_duplicate_quote_and_unanchored_model_output_are_rejected():
    rows,seed,hit = fixture()
    rows[2]['text']=rows[0]['text']
    assert not checks.assess(direct,rows,seed,seed['claim'],[hit])['accepted']
    def wrong(*args):
        return dict(quote='nonexistent words',role='request',fact='',verdict='direct')
    assert not checks.assess(wrong,rows,seed,seed['claim'],[hit])['accepted']


def test_failed_search_cannot_drift_to_two_unrelated_new_threads():
    rows,seed,hit = fixture()
    rows[0]['text']='Open hours are listed'
    rows.append(dict(rows[2],url='https://example.org/3',text='I want more hours'))
    assert not checks.assess(direct,rows,seed,seed['claim'],[hit,dict(hit,url=rows[3]['url'])])['accepted']


def test_retrieval_preserves_matched_reply_and_ignores_foreign_hit():
    rows,seed,hit = fixture()
    rows[2]['source']='web'
    rows[2]['comments']=['first','second','third']
    rows.append(dict(rows[1],url='https://example.org/4',text='not retrieved'))
    def model(stage,prompt,*args):
        data = json.loads(prompt.split(b.CONFIRM)[1])
        assert 'third' in data['threads']['3'] and '4' not in data['threads']
        return {'p0':dict(grade='weak',first=1,second=3,claim='',detail='')}
    assert b.confirm(model,rows,[seed],retrieved={hit['url']:{3}})==[]


def test_revision_stop_and_repeat_do_not_trigger_search():
    rows,seed,hit = fixture()
    entry = checks.assess(direct,rows,seed,seed['claim'],[])
    for action,claim in [('stop','other'),('search',seed['claim'].upper())]:
        assert checks.revision(lambda *a:dict(action=action,claim=claim,counterQuery='reverse'),
                               rows,entry) is None


def test_retry_limit_and_counterexample_retention(monkeypatch):
    rows,seed,hit = fixture()
    entry = dict(checks.assess(direct,rows,seed,seed['claim'],[]),seed=seed)
    report = {'product-AA':dict(entries={0:entry},fingerprint='test')}
    settings = dict(topics=['product'],maxRevisions=2,retrievedPerLead=3,counterSearchLimit=2)
    with pytest.raises(ValueError,match='one revision'):
        exp.retry(None,None,settings,report)
    settings['maxRevisions']=1
    monkeypatch.setattr(b,'cells',lambda *a:[('product','AA',rows)])
    monkeypatch.setattr(exp,'search',lambda *a:[
        dict(cell='product-AA',lead='new',retrieved=[]),
        dict(cell='product-AA',lead='opposite',retrieved=[hit])])
    plans = []
    def model(stage,*args):
        if stage=='revise':
            plans.append(stage)
            return dict(action='search',claim='new',counterQuery='opposite')
        vote = direct(stage,*args)
        if 'late access' in vote['quote']:
            vote['verdict']='against'
        return vote
    exp.retry(model,None,settings,report)
    assert plans==['revise'] and not entry['accepted']
    assert entry['retry']['counterexamples']==1 and entry['retry']['challengers']==[hit['url']]
