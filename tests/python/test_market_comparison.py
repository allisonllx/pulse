import json

import pytest

from collector import market_counters, market_report, market_review, market_search, market_seeds


def passage(market, num, text):
    return dict(market=market,url=f'https://example.org/{num}',passage=0,text=text,
                discussion=True,subject='commuting')


def sample():
    return dict(passages={
        'a':passage('SG',1,'I cycle to work.'),
        'b':passage('JP',2,'I take the train.'),
        'a2':passage('SG',1,'Someone else cycles.'),
        'c':passage('JP',3,'I cycle to work too.'),
        'c2':passage('JP',3,'I never cycle.'),
        'd':passage('SG',4,'I take the train too.'),
        'e':passage('JP',5,'I drive a car.'),
    },anchors={'a':{},'b':{}})


def decision():
    return dict(left=dict(voice='experience',quote='I cycle',answer='Cycles.'),
                right=dict(voice='experience',quote='take the train',answer='Uses rail.'),
                fit='response',question='How do people commute?',interest=1,followup='What distance?')


def test_original_passage_required_before_search():
    seed = dict(fact='Cycles.',kind='action',need='commute',text='I cycle to work.',
                context='I ride the bus.')
    def model(*args):
        return {f's{i}':dict(quote=q,verdict='support') for i,q in
                enumerate(('I cycle','I ride the bus','I cycle daily','I'))}
    checked = market_seeds.validate(model,'commuting',[seed]*4)
    assert [s['verdict'] for s in checked]==['support','unanchored','unanchored','unanchored']
    with pytest.raises(ValueError,match='Incomplete'):
        market_seeds.validate(lambda *args:{},'commuting',[seed])


def test_search_balances_validated_and_discussion_without_reusing_threads():
    bank = sample()
    bank['passages']['e']['discussion'] = False
    scores = dict.fromkeys(bank['passages'],0.5)
    scores.update(e=1,c=0.9,a2=0.99)
    found = market_search.shortlist(bank,'a',scores)
    assert [(r['id'],r['via']) for r in found]==[
        ('b','validated'),('c','discussion'),('e','semantic')]


def test_reciprocal_search_excludes_seed_threads_and_duplicate_replies():
    bank = sample()
    scores = dict.fromkeys(bank['passages'],0.5)
    hits = market_counters.rank(bank,dict(a='a',b='b'),dict(left=scores,right=scores))
    assert hits==dict(left_a=['d'],left_b=['c','e'],right_a=['d'],right_b=['c','e'])


@pytest.mark.parametrize('change,expected',[
    ('weak','weak link'),('invalid','invalid voice'),('advice','advice only'),
    ('misquote','quote mismatch'),('ordinary','accepted')])
def test_final_review_distinguishes_quality_from_evidence(change,expected):
    v = decision()
    if change=='weak':
        v['fit']='weak'
    elif change=='invalid':
        v['left']['voice']='invalid'
    elif change=='advice':
        v['left']['voice']=v['right']['voice']='advice'
    elif change=='misquote':
        v['left']['quote']='I cycle every weekday'
    else:
        v['interest']=0
    draft = dict(a='a',b='b',question='How do people commute?')
    assert market_review.judge(lambda *args:v,sample(),draft)[1]==expected


def test_cross_market_hit_has_priority_and_unanchored_hits_are_dropped():
    v = decision()
    draft = dict(a='a',b='b',searches=dict(left_b=['c','c2','e'],right_a=['d']))
    votes = [dict(id='0',side='left',quote='I cycle to work'),
             dict(id='1',side='left',quote='I never cycle'),
             dict(id='2',side='right',quote='I take the train')]
    hits = market_review.challenge(lambda *args:dict(matches=votes),sample(),draft,v)
    assert hits==[dict(key='c',side='left',cross=True,quote='I cycle to work')]
    same = [dict(side=s,cross=False) for s in ('left','right')]
    assert market_review.confidence(v,hits+same)=='overlap flagged'
    assert market_review.confidence(v,same)=='additional support on both sides'
    assert market_review.confidence(v,same[:1])=='exploratory'
    v['right']['voice']='advice'
    assert market_review.confidence(v,same)=='exploratory'


def test_export_keeps_links_and_flags_voice_changes_without_raw_evidence():
    bank = sample()
    bank['passages']['a']['text']='How to commute? I cycle to work.'
    row = dict(a='a',b='b',stage='pairs',confidence='exploratory',hits=[],review=decision())
    lead = market_report.make_lead(row,dict(leftKind='request',rightKind='action'),bank['passages'])
    assert len(lead['left']['flags'])==2 and not lead['right']['flags']
    assert lead['left']['url']==bank['passages']['a']['url']
    assert 'quote' not in json.dumps(lead) and 'I cycle' not in json.dumps(lead)


def test_stale_sample_fails_before_verification():
    with pytest.raises(ValueError,match='sample'):
        market_review.run(None,sample(),dict(fingerprint='outdated',pairs=[]))
