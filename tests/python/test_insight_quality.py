import json
from itertools import product

import pytest

from collector import insight_quality as quality


def vote(**overrides):
    return dict(dict.fromkeys(quality.DIMENSIONS,2),supported=True,note='test') | overrides


def test_frozen_rules_and_input_lock(monkeypatch,tmp_path):
    path = tmp_path/'quality.sha256'
    path.write_text('0'*64+'  collector/insight_quality.py\n')
    monkeypatch.setattr(quality,'LOCK',path)
    with pytest.raises(ValueError,match='changed'):
        quality.check_lock()


def test_editorial_grade_has_hard_requirements():
    single = ['forum','forum']
    dual = ['forum','blog']
    assert quality.grade(vote(),single,0)['total']==9
    assert quality.grade(vote(),dual,0)['total']==10
    assert quality.grade(vote(supported=False),dual,0)['tier']=='disputed'
    assert quality.grade(vote(evidence=0),dual,0)['tier']=='disputed'
    assert quality.grade(vote(),dual,1)['tier']=='background'
    for k in ('novelty','depth','explanation'):
        assert quality.grade(vote(**{k:0}),dual,0)['tier']=='background'
    assert quality.grade(vote(specificity=1),dual,0)['tier']=='background'
    assert quality.grade(vote(novelty=1,depth=1,explanation=1),single,0)['tier']=='background'
    assert quality.grade(vote(novelty=1,depth=2,explanation=1),single,0)['tier']=='shortlist'
    for v in (True,3,'1'):
        with pytest.raises(ValueError):
            quality.grade(vote(novelty=v),dual,0)


def test_better_score_cannot_override_evidence_failure():
    for values in product(range(3),repeat=5):
        result = quality.grade(vote(**dict(zip(quality.DIMENSIONS,values)),supported=False),['a','b'],0)
        assert result['tier']=='disputed' and result['scores']['evidence']==0


def fixture():
    refs = [dict(direct=True,url=f'https://example.org/{n}',channel='forum',
                 checkedQuote=f'Actual experience {n} @someone',arm='private-tag') for n in (1,2)]
    return dict(accepted=dict(evidence=refs,claim='Choose short trips',kind='action'),
                counterexamples=0,retry=dict(counterexamples=1),manual='review notes')


def test_editor_does_not_receive_labels_or_rescue_rejections():
    assert quality.evaluate(None,'topic',dict(accepted=None)) is None
    def model(stage,prompt,schema,limit):
        assert stage=='editorial'
        assert not any(s in prompt for s in ('private-tag','example.org','@someone','review notes'))
        data = json.loads(prompt.split(quality.RUBRIC)[1])
        assert len(data['excerpts'])==2 and data['opposingReports']==1
        return vote()
    assert quality.evaluate(model,'topic',fixture())['tier']=='background'


@pytest.mark.parametrize('change',[dict(url='http://example.org/1?utm_source=social'),dict(direct=False),
                                   dict(checkedQuote='')])
def test_missing_duplicate_or_ungrounded_evidence_cannot_enter_review(change):
    entry = fixture()
    entry['accepted']['evidence'][1].update(change)
    with pytest.raises(ValueError,match='grounded'):
        quality.evaluate(None,'topic',entry)
