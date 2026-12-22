"""Private, resumable Monid cache. Only explicitly free, known endpoints can run."""
import hashlib
import json
import os
import time
from pathlib import Path
from tempfile import NamedTemporaryFile

import httpx
from dotenv import dotenv_values

WEB = '/free/search'
SOCIAL = ('reddit', 'instagram', 'tiktok', 'youtube')
ALLOWED = {('tinyfish', WEB)} | {
    ('sft', f'/free/{site}/{op}') for site in SOCIAL
    for op in ('comments', 'search') if (site, op) != ('instagram', 'search')
}


def save(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile('w', dir=path.parent, delete=False, encoding='utf-8') as tmp:
        json.dump(value, tmp, ensure_ascii=False, separators=(',', ':'))
    os.replace(tmp.name, path)


def free(price):
    return (isinstance(price, dict) and price.get('type') == 'PER_CALL'
            and price.get('amount') == {'currency': 'USD', 'value': 0}
            and price.get('flatFee') in (None, 0))


class Monid:
    def __init__(self, cache, *, offline=False, transport=None):
        self.cache = Path(cache)
        self.offline = offline
        self.checked = set()
        self.paused = set()
        self.calls = 0
        self.next_web = 0
        token = os.getenv('MONID_API_KEY') or dotenv_values('.env.local').get('MONID_API_KEY')
        if not offline and not token:
            raise ValueError('Set MONID_API_KEY in .env.local or use --offline.')
        self.client = httpx.Client(base_url='https://api.monid.ai/v1/', timeout=90,
                                   transport=transport, follow_redirects=False,
                                   headers={'Authorization': f'Bearer {token}'})

    def fetch(self, endpoint, params):
        provider = 'tinyfish' if endpoint == WEB else 'sft'
        target = dict(provider=provider, endpoint=endpoint)
        if (provider, endpoint) not in ALLOWED:
            raise ValueError('Endpoint is outside the free research allowlist.')
        request = {**target, 'input': {'queryParams' if endpoint == WEB else 'body': params}}
        digest = hashlib.sha256(json.dumps(request, sort_keys=True).encode()).hexdigest()
        path = self.cache / (digest + '.json')
        if path.exists():
            return json.loads(path.read_text())
        if self.offline or provider in self.paused:
            return {'status': 'uncached' if self.offline else 'quota'}
        try:
            if endpoint not in self.checked:
                r = self.client.post('inspect', json=target)
                if r.status_code == 429:
                    self.paused.add(provider)
                    return {'status': 'quota'}
                info = r.raise_for_status().json()
                if (any(info.get(k) != v for k, v in target.items())
                        or 'free' not in info.get('tags', []) or not free(info.get('price'))):
                    raise ValueError(f'Cannot confirm zero pricing for {endpoint}.')
                self.checked.add(endpoint)
            if endpoint == WEB:
                time.sleep(max(0, self.next_web - time.monotonic()))
                self.next_web = time.monotonic() + 2.1
            self.calls += 1
            response = self.client.post('run', json=request)
            if response.status_code == 429:
                self.paused.add(provider)
                return {'status': 'quota'}
            if response.status_code not in (200, 404):
                response.raise_for_status()
            data = response.json()
        except httpx.HTTPStatusError as exc:
            if exc.response.status_code in (401, 403):
                raise ValueError('Monid authentication or permissions failed.') from None
            return {'status': f'http-{exc.response.status_code}'}
        except httpx.RequestError:
            return {'status': 'connection-error'}
        if (not free(data.get('price')) or data.get('cost') != {'value': 0, 'currency': 'USD'}
                or any(data.get(k) != v for k, v in target.items())):
            raise ValueError('Unexpected Monid pricing or endpoint. Stopping.')
        code = data.get('providerResponse', {}).get('httpStatus')
        if code == 429:
            self.paused.add(provider)
            return {'status': 'quota'}
        if data.get('status') != 'COMPLETED' or code not in (200, 404):
            return {'status': 'provider-error'}
        output = data.get('output') or {}
        field = ('results' if endpoint == WEB else 'comments' if endpoint.endswith('/comments')
                 else 'posts' if 'reddit' in endpoint else 'videos')
        rows = output.get(field, []) if code == 200 else []
        result = dict(status='ok' if rows else 'empty', rows=rows, fetched=data['completedAt'])
        save(path, result)
        return result
