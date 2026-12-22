"""Common English controls and separately labelled, locally phrased searches."""
from dataclasses import dataclass

from . import holdout

MARKETS = {
    'SG': ('Singapore', 'en', 'Singapore'),
    'JP': ('Japan', 'ja', '東京'),
    'KR': ('South Korea', 'ko', '서울'),
    'TH': ('Thailand', 'th', 'กรุงเทพ'),
    'ID': ('Indonesia', 'id', 'Jakarta'),
}
# Each list follows MARKETS order. The English control is never location-qualified.
TOPICS = {
    'matcha': ('Matcha', [
        ('matcha cafe', '抹茶カフェ', '말차 카페', 'คาเฟ่มัทฉะ', 'kedai matcha'),
    ]),
    'microdramas': ('Microdramas', [
        ('vertical short drama', '縦型ショートドラマ', '숏폼 드라마', 'ละครสั้นแนวตั้ง', 'drama pendek vertikal'),
    ]),
    'travel': ('Capsule hotels & glamping', [
        ('capsule hotel', 'カプセルホテル', '캡슐호텔', 'โรงแรมแคปซูล', 'hotel kapsul'),
        ('glamping', 'グランピング', '글램핑', 'แกลมปิ้ง', 'glamping'),
    ]),
    **holdout.TOPICS,
}


@dataclass(frozen=True)
class Query:
    market: str
    subject: str
    source: str
    term: str
    language: str

    def web(self):
        params = dict(query=self.term, location=self.market, language=self.language)
        if self.source not in ('control', 'web'):
            params['include_domains'] = self.source + '.com'
        return params


def queries(topic, markets=MARKETS):
    for terms in TOPICS[topic][1]:
        for code in markets:
            name, lang, local = MARKETS[code]
            term = terms[list(MARKETS).index(code)]
            yield Query(code, terms[0], 'control', terms[0], 'en')
            yield Query(code, terms[0], 'web', f'{term} {local}', lang)
            for source in ('instagram', 'tiktok', 'reddit', 'youtube'):
                # Reddit travel and local advice communities often use English.
                if source == 'reddit':
                    yield Query(code, terms[0], source, f'{terms[0]} {name}', 'en')
                else:
                    yield Query(code, terms[0], source, f'{term} {local}', lang)
