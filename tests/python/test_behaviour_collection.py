import pytest

from collector import behaviour_search as search, behaviour_collect as collection
from collector import behaviour_recovery as recovery, behaviour_passages as checks
from collector import behaviour_interpret as interpretation, behaviour_expand as expand
from collector.monid import WEB


def plan():
    return dict(markets=['SG','JP'],subject='running club',action='waiting',alternative='leaving',
                local={'en':'wait','ja':'遅刻'})


def candidate(post,market='SG',intent='action',basis='local community'):
    return dict(topic='running',intent=intent,rank=1,site='reddit',market=market,basis=basis,
                url='https://www.reddit.com/r/asksingapore/comments/'+post)


def test_controlled_search_endpoints_and_scope():
    queries=list(search.queries('running',plan()))
    assert len(queries)==6
    assert all(collection.request(q)[0]==WEB for _,q in queries)
    assert [q.language for _,q in queries]==['en','en','en','en','en','ja']
    assert collection.comment_request(candidate('post'))[0]=='/free/reddit/comments'
    with pytest.raises(ValueError):
        list(search.queries('running',dict(plan(),action='@handle')))
    with pytest.raises(ValueError):
        list(search.queries('running',dict(plan(),markets=['SG','SG'])))


def test_selection_prefers_local_and_diversifies_while_excluding_old_and_ambiguous():
    candidates = [candidate('old'),candidate('x'),candidate('x','JP'),candidate('a'),
                  candidate('b'),candidate('c',intent='alternative'),candidate('d',intent='local'),
                  candidate('e',basis='place mention')]
    rows = collection.select(candidates,{'reddit:old'})
    assert [x['url'].split('/')[-1] for x in rows]==['a','c','d']


def test_recovery_cannot_override_geography_or_invent_text():
    _,q=next(search.queries('running',plan()))
    row=dict(url=candidate('post')['url'],title='Run together',snippet='Tokyo practice')
    assert recovery.candidate(row,q) is None
    option=recovery.candidate(dict(row,snippet='Singapore practice'),q)
    option.update(rank=1,subject=q.subject)
    def model(*args):
        return dict(items=[dict(id='0',quote='not found')])
    assert not recovery.choose(model,[option],1)
    assert not recovery.choose(model,[option],0)


def test_new_evidence_cannot_replace_an_old_observation():
    with pytest.raises(ValueError):
        expand.merge({}, {'1':{}}, {}, {'1':{}})
    with pytest.raises(ValueError):
        expand.merge({'p':{}},{},{'p':{}},{})
    bank,facts=expand.merge({'p':1},{'0':1},{'q':2},{'n0':2})
    assert bank=={'p':1,'q':2} and facts=={'0':1,'n0':2}


def test_deduplication_and_eligible_pairs():
    a=dict(candidate('a'),channel='reddit',account=1,text='I travel by bus to reach the office')
    b=dict(candidate('b'),channel='reddit',account=2,text='I took a train to my desk')
    sources={'a':a,'b':b,'c':dict(b,account=1),'d':dict(a,account=None)}
    assert list(checks.distinct_accounts(sources))==['a','b']
    assert checks.eligible_pairs(sources)==[('a','b')]


def test_disjoint_quotes_still_require_individual_anchors():
    p=dict(text='I changed my plans. Something else. I took the bus.',start=5)
    def model(*args):
        return dict(supported=True,quotes=['I changed my plans','I took the bus'])
    spans=checks.confirm(model,'shared action',p)
    assert len(spans)==2 and spans[0]['start']==5
    assert checks.confirm(lambda *args:dict(supported=True,quotes=['I changed ... bus']),'action',p) is None
    assert checks.confirm(lambda *args:dict(supported=True,quotes=[]),'action',p) is None


def test_no_escalation_for_old_leads():
    assert not interpretation.involves_new(None)
    assert not interpretation.involves_new(dict(ids=['0','4']))
    assert interpretation.involves_new(dict(ids=['0','n1']))


def test_pairwise_requires_real_accounts_and_distinct_threads():
    a=dict(candidate('a'),channel='reddit',account=1,text='I went to a nearby coworking space')
    b=dict(candidate('b'),channel='reddit',account=2,text='I bought an office pass')
    bank={'a':a,'b':b}
    facts={i:dict(key=i,location='local community') for i in bank}
    def model(*args):
        return dict(shared=False,action='')
    assert checks.pairwise(model,bank,facts)==dict(eligible=1,matches=[])
    bank['b']['account']=1
    assert checks.pairwise(None,bank,facts)==dict(eligible=0,matches=[])
    bank['b']['account']=2
    facts['a']['location']='unknown'
    assert not checks.pairwise(None,bank,facts)['eligible']
