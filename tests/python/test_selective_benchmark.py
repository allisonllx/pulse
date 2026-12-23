from collections import Counter
from types import SimpleNamespace

import pytest

from collector import hypothesis_collect as collect, hypothesis_independence as identity
from collector import hypothesis_verify as verify, selective_interpret as route


def job(**kwargs):
    return dict(dict(scope='matched', status='eligible', action='keep original', matches=[]), **kwargs)


def test_route_prefers_question_win_and_preserves_success():
    winner = job(outcome='new')
    kept = job(action='useful hypothesis')
    others = [job(status='source review'), job(scope='research only'), kept,
              job(matches=[dict(check=dict(decision='direct'))])]
    assert route.route(others) is None
    assert route.route([job(), winner, *others]) is winner
    assert route.target([winner, kept]) is kept


@pytest.mark.parametrize('value,lang', [('example.com', 'en'), ('site:other', 'en'), ('@person', 'en'),
                                        ('wrong script', 'ja'), ('不要', 'en'), ('a'*91, 'en')])
def test_reject_arbitrary_search(value, lang):
    with pytest.raises(ValueError):
        collect.phrase(value, lang)


def test_scoped_market_queries_and_fallback():
    plan = dict(subject='running club', markets={'SG':'en', 'JP':'ja'},
                phrases=dict(decision='joining fees', rival={'en':'free training','ja':'無料'}))
    jobs = list(collect.queries('running', plan))
    assert len(jobs) == 4
    assert jobs[0][1].web()['include_domains'] == 'reddit.com'
    assert jobs[3][1].language == 'ja'
    assert len(list(collect.gap_queries(plan, {'SG':'training', 'TH':'other'}))) == 1


def test_one_thread_per_slot_ignore_url_variants_and_cross_market_duplicates():
    def row(post, market='SG'):
        return dict(url=f'https://www.reddit.com/r/ask/comments/{post}/slug', market=market, intent='rival')
    rows = [row('old'), row('both'), row('both', 'JP'), row('ok'), row('other')]
    assert list(collect.choose(rows, {'reddit:old'}, Counter())) == [row('ok')]


def test_unanchored_match_and_overlapping_vote_dropped():
    row = dict(title='not evidence', text='The price went up so I changed shops')
    def model(*args):
        return dict(matches=[dict(id='0',quote='not evidence'), dict(id='0',quote=row['text'])])
    draft = dict(question='How?', primary=dict(prediction='a'), alternative=dict(prediction='b'))
    assert not list(verify.screen(model, draft, [row]))


def test_independent_recheck_demotes_weak_match():
    row = dict(market='JP', basis='local community', url='post', position=0, intent='rival',
               text='I changed shops last month')
    vote = dict(direction='supports', prediction='primary', quote=row['text'], observation='Changed shops')
    def model(stage, *args):
        if stage == 'entail':
            return dict(supported=True, limitation='missing reason')
        return dict(decision='insufficient',reason='no fee comparison')
    draft = dict(question='Why?', primary=dict(prediction='Fees made them switch'))
    assert verify.verify(model, draft, row, vote)['status'] == 'context'


def test_same_author_excluded_even_on_new_thread():
    text = 'When I checked the building last year there were access restrictions'
    old = dict(market='SG', channel='reddit', url='https://www.reddit.com/r/asksg/comments/old', text=text)
    new = dict(market='SG', site='reddit', url='https://www.reddit.com/r/asksg/comments/new',
               text=text+' in the morning', position=0)
    match = dict(market='SG', basis='local community', url=new['url'], position=0, status='direct')
    def fetch(endpoint, params):
        source = new if params['post'] == new['url'] else old
        return dict(status='ok', rows=[dict(text=source['text'], author='User' if source == old else 'user')])
    assert identity.check(SimpleNamespace(fetch=fetch), match, [new], [old]) == ('same account', None)
    assert identity.identify([dict(author='[deleted]', text=text)], text) is None
    assert identity.identify([dict(author='a', text=text), dict(author='b', text=text)], text) is None


def test_contrasts_need_both_markets_opposing_outcomes_and_a_retained_idea():
    plan = dict(scope='matched', retained=True, markets={'JP':'ja','SG':'en'})
    a = dict(market='JP', status='direct', url='one', prediction='primary', direction='supports')
    b = dict(a, market='SG', url='two', prediction='alternative')
    assert verify.classify(plan, [a]) == 'direct evidence only'
    assert verify.classify(plan, [a, dict(b,prediction='primary')]) == 'direct evidence only'
    assert verify.classify(plan, [a,b]) == 'contrast for review'
    assert verify.classify(plan, [a,b,dict(b,direction='challenges')]) == 'challenge or conflict'
    assert verify.classify(dict(plan, retained=False), [a,b]) == 'research only'
