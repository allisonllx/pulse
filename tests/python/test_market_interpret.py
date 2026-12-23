from unittest.mock import Mock

import pytest

from collector import market_interpret as stage
from collector import market_interpret_eval as evaluation
from collector import market_interpret_report as report
from collector import market_interpret_refine as refine
from collector import market_interpret_rank as rank


def sample():
    def passage(n,m='SG'):
        return dict(text=f'I borrowed a bicycle on day {n}.',segment='reply',start=0,end=20,
                    passage=1,market=m,discussion=True,subject='transport',url=f'https://example.org/{n}')
    bank=dict(passages=dict(a=passage(1),b=passage(2,'JP'),reply=passage(1),c=passage(3),
                            d=passage(4),e=dict(passage(5),segment='unresolved')))
    job=dict(refs=['a','b'],scope='matched',id='0',baseline='Why borrow?',
             observations={k:dict(voice='experience',answer='Borrowed a bike.') for k in stage.SIDES},
             draft=dict(primary=dict(hypothesis='Maybe cost',prediction='More at lower prices'),
                        alternative=dict(hypothesis='Maybe convenience',prediction='More when nearby'),
                        question='Would a discount affect borrowing?',test='Change price.',
                        limitation='Very few observations.'),checked=['c','d'])
    return bank,job


def verdict():
    return dict(left=dict(supported=True,quote='I borrowed a bicycle on day 1'),
                right=dict(supported=True,quote='I borrowed a bicycle on day 2'),
                grounded=True,distinct=True,testable=True,matches=[],caveat='Small sample')


def test_only_exact_unit_identifiers_can_be_used():
    bank,_=sample()
    ref=dict(bank['passages']['b'],market='Japan')
    assert stage.locate(bank,ref)=='b'
    with pytest.raises(ValueError):
        stage.locate(bank,dict(ref,start=2))
    with pytest.raises(ValueError):
        stage.locate(bank,dict(bank['passages']['a'],market='Singapore'))


def test_balanced_search_cannot_reuse_original_threads():
    bank,job=sample()
    scores={k:dict.fromkeys(bank['passages'],1) for k in stage.THEORIES}
    scores['alternative']['d']=2
    assert stage.shortlist(bank,job,scores)==['c','d']


@pytest.mark.parametrize('field,status',[('grounded','weak bridge'),('testable','weak test'),
                                         ('distinct','weak test')])
def test_hypotheses_must_be_relevant_distinct_and_testable(field,status):
    bank,job=sample()
    assert stage.screen(bank,job,dict(verdict(),**{field:False}))==status


def test_unanchored_fact_and_weak_pair_never_pass_to_matched_set():
    bank,job=sample()
    assert stage.screen(bank,job,verdict())=='eligible'
    job['scope']='research only'
    assert stage.screen(bank,job,verdict())=='research only'
    decision=verdict()
    decision['right']['quote']=decision['left']['quote']
    assert stage.screen(bank,job,decision)=='source review'


def test_only_independently_confirmed_evidence_is_linked():
    bank,job=sample()
    job['scope']='research only'
    decision=verdict()
    match=dict(quote='I borrowed a bicycle',prediction='primary',direction='supports')
    decision['matches']=[dict(match,id='0'),dict(match,id='0'),dict(match,id='1',quote='fabricated')]
    stage.audit(Mock(return_value=decision),bank,job)
    assert len(job['matches'])==1
    with pytest.raises(KeyError):
        report.safe_export(bank,job)
    refine.confirm(Mock(return_value=dict(decision='insufficient',reason='No price')),bank,job)
    result=report.safe_export(bank,job)
    assert result['matches']==[] and result['candidateMatches']==1
    assert 'verification' not in result and 'text' not in result['observations'][0]
    assert evaluation.summary([result])['matched']==0


def test_reversed_vote_and_grounding_veto():
    bank,job=sample()
    axis=dict(novelty=1,depth=1,value=1,grounded=True)
    model=Mock(return_value=dict(A=axis,B=axis,winner='A',note='A'))
    votes=[evaluation.ballot(model,bank,job,x) for x in (False,True)]
    assert [v['winner'] for v in votes]==['baseline','new']
    assert evaluation.outcome('eligible',votes)=='inconclusive'
    assert evaluation.outcome('eligible',votes[1:]*2)=='new'
    assert evaluation.outcome('source review',votes[1:]*2)=='withheld'
    votes[0]['new']['grounded']=False
    assert evaluation.outcome('eligible',votes)=='grounding disputed'
    assert all('Maybe cost' not in call.args[1] for call in model.call_args_list)


def test_rating_never_upgrades_disputed_or_unmatched_comparisons():
    item=dict(scope='matched',status='eligible',outcome='new')
    vote=dict(grounded=True,discriminating=True,preference='interpretation',novelty=2,depth=2,value=2)
    assert rank.recommendation(item,vote)=='standout hypothesis'
    assert rank.recommendation(item,dict(vote,novelty=1))=='useful hypothesis'
    for field in ('grounded','discriminating'):
        assert rank.recommendation(item,dict(vote,**{field:False}))=='keep original'
    assert rank.recommendation(dict(item,outcome='inconclusive'),vote)=='keep original'
    assert rank.recommendation(dict(item,scope='research only'),vote)=='research only'
