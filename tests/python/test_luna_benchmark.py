"""No network or API key is needed to test the optional OpenAI benchmark."""
import json

import httpx
import pytest

from collector import luna_benchmark as luna, reasoning as rf


def test_cache_writes_are_priced_once_by_lifetime():
    details = dict(cached_tokens=4, cache_write_tokens=7,
                   cache_write_tokens_details=dict(ttl_30m_tokens=5, ttl_12h_tokens=2))
    assert luna.price(dict(input_tokens=12, input_tokens_details=details, output_tokens=1)) == 176.5


def test_luna_only_sends_explicit_live_requests(tmp_path, monkeypatch):
    monkeypatch.setattr(rf, 'ROOT', tmp_path)
    monkeypatch.setenv('OPENAI_API_KEY', 'fixture-secret')
    requests = []

    def fake(request):
        assert str(request.url) == 'https://api.openai.com/v1/responses'
        assert request.headers['Authorization'] == 'Bearer fixture-secret'
        requests.append(json.loads(request.content))
        return httpx.Response(200, json=dict(
            status='completed', model='gpt-6-luna',
            usage=dict(input_tokens=150, input_tokens_details=dict(cached_tokens=10),
                       output_tokens=12, output_tokens_details=dict(reasoning_tokens=0)),
            output=[dict(type='message', content=[dict(type='output_text', text='{"yes":true}')])]))

    def check(backend):
        return rf.verifier.classify('support',dict(passage='The ferry departs at dawn.',
                                                   claim='It leaves at dawn.', expected=False),backend)

    with httpx.Client(transport=httpx.MockTransport(fake)) as client:
        offline = luna.Luna(client)
        live = luna.Luna(client,live=True)
        with pytest.raises(RuntimeError,match='Cache miss'):
            check(offline)
        with pytest.raises(ValueError):
            rf.infer('verify_support','example',{},model=live.model)
        assert check(live) and check(offline)
        assert live.spent == 2010 and not offline.spent
        assert len(requests) == 1
        body = requests[0]
        assert body['instructions'] == rf.SYSTEM and body['max_output_tokens'] == 24
        assert body['reasoning'] == {'effort':'none'} and not body['store']
        assert body['text']['format']['strict'] and 'expected' not in body['input']
        assert 'fixture-secret' not in next((tmp_path/'calls').glob('*.json')).read_text()
        live.spent = luna.LIMIT - 1
        with pytest.raises(RuntimeError,match='limit'):
            live('axes','new prompt',{},340)
        assert len(requests) == 1


def test_failed_replay_restores_local_model(tmp_path,monkeypatch):
    monkeypatch.setattr(rf,'ROOT',tmp_path)
    with pytest.raises(RuntimeError,match='Cache miss'):
        luna.run(luna.Luna(None), [], 'batch')
    assert rf.ACTIVE_MODEL.get() == rf.MODEL
    assert rf.BENCHMARK_BACKEND.get() is None
