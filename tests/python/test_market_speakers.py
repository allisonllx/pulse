from unittest.mock import Mock

import pytest

from collector import market_speakers as experiment, market_speaker_report as report
from collector import speaker_evidence as evidence


def passage(text='Is this free? You pay per hour.',reply=0):
    return dict(text=text,url='https://example.org/thread',passage=reply,subject='travel',market='SG')


def test_uses_exact_cached_title_only_and_preserves_offsets():
    p=passage()
    index={evidence.b.url_key(p['url']):{'Is this free?'}}
    parts=evidence.separate(p,index)
    assert [s['text'] for s in parts]==['Is this free?','You pay per hour.']
    assert [s['segment'] for s in parts]==['title','excerpt']
    for s in parts:
        assert s['text']==p['text'][s['start']:s['end']]
    assert evidence.separate(p,{})[0]['segment']=='unresolved'
    assert len(evidence.separate(p,{evidence.b.url_key(p['url']):{'Is this','Is this free?'}}))==1


def test_reply_is_never_split_by_punctuation_or_title_match():
    p=passage(reply=2)
    part,=evidence.separate(p,{evidence.b.url_key(p['url']):{'Is this free?'}})
    assert part['text']==p['text'] and part['segment']=='reply'


def test_multiple_comment_headers_do_not_merge_speakers():
    p=passage('Title text ## [redacted] · 12 points 第一条回复 ## [redacted] · 1 point 別の答え')
    parts=evidence.separate(p,{})
    assert [s['text'] for s in parts]==['Title text','第一条回复','別の答え']
    assert len({s['url'] for s in parts})==1


def sample():
    a=passage()
    c=dict(passage('I used a pass.',1),market='JP',url='https://example.org/other')
    return evidence.partition(dict(passages={'a':a,'c':c},topic='test'),
                              {evidence.b.url_key(a['url']):{'Is this free?'}})


def draft():
    return dict(a='a/0',b='c/0',leftKind='request',rightKind='experience',
                left='Asks if free.',right='Used a pass.',question='Any charges?')


def test_cross_source_selection_fails_closed():
    model=Mock(return_value=dict(draft(),a='c/0'))
    with pytest.raises(ValueError,match='outside'):
        experiment.reconstruct(model,sample(),dict(a='a',b='c',question='Terms?'))


def test_quote_from_another_speaker_rejected_even_on_same_page():
    model=Mock(side_effect=[draft(),dict(first=dict(quote='You pay per hour.',supported=True),
            second=dict(quote='used a pass',supported=True),relation='related')])
    result=experiment.assess(model,sample(),dict(a='a',b='c',question='Terms?'))
    assert result['reason']=='quote mismatch'
    assert 'You pay per hour.' not in model.call_args.args[1]


def test_different_speakers_do_not_inflate_thread_pair_count():
    bank=sample()['passages']
    first=dict(left=dict(bank['a/0'],voice='request'),right=dict(bank['c/0'],voice='experience'),
               fit='complement',interestScore=1)
    second=dict(first,left=dict(bank['a/1'],voice='experience'),fit='response')
    assert list(report.unique([first,second]))==[second]


def test_stale_partition_cannot_be_reported():
    raw=dict(passages={})
    digest=evidence.b.digest(raw)
    with pytest.raises(ValueError,match='changed'):
        report.compare(dict(raw=raw,split=raw),dict(fingerprint=digest),
                       dict(fingerprint=digest,partition='stale'))
