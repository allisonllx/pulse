"""Conservative, reproducible topic and place checks on public search results."""
import re
import unicodedata
from urllib.parse import parse_qs, urlsplit, urlunsplit

from .monid import SOCIAL
from . import holdout

# A place mention is evidence about the text, never the author's residence.
PLACES = {
    'SG': r'singapore|シンガポール|싱가포르|สิงคโปร์|新加坡|#sg(?:food|cafe|tiktok|matcha)|mandai|orchard road|sentosa',
    'JP': r'\bjapan\b|tokyo|kyoto|osaka|shinjuku|shibuya|東京|京都|日本|大阪|新宿|渋谷|福岡|北海道',
    'KR': r'\b(?:south )?korea\b|seoul|busan|jeju|서울|한국|부산|제주|홍대|성수동|강남',
    'TH': r'thailand|bangkok|chiang mai|phuket|pattaya|กรุงเทพ|เชียงใหม่|ภูเก็ต|พัทยา|ประเทศไทย|กทม',
    'ID': r'indonesia|jakarta|bandung|\bbali\b|bogor|surabaya|jogja|yogyakarta|blok m\b|puncak',
}
COMMUNITIES = {
    'SG': {'singapore', 'asksingapore', 'singaporeeats', 'asksg', 'singaporetravel'},
    'JP': {'japan', 'japantravel', 'japantraveltips', 'tokyo', 'japanlife', 'osaka'},
    'KR': {'korea', 'koreatravel', 'seoul', 'living_in_korea'},
    'TH': {'thailand', 'bangkok', 'thailandtourism', 'chiangmai'},
    'ID': {'indonesia', 'jakarta', 'bali', 'bandung'},
}
SUBJECTS = {
    **holdout.SUBJECTS,
    'matcha cafe': r'matcha|抹茶|말차|มัทฉะ|มัทชะ|มัทช่า',
    'vertical short drama': (r'micro[- ]?drama|(?:short|vertical|mini)[ -]?(?:form )?(?:drama|series)|'
                             r'reelshort|dramabox|shortmax|ショートドラマ|縦型ドラマ|短編ドラマ|숏폼|쇼트폼|'
                             r'ละคร(?:สั้น|แนวตั้ง)|ซีรีส์(?:สั้น|แนวตั้ง)|drama (?:pendek|vertikal)|dracin'),
    'capsule hotel': r'capsule|pod hotel|kapsul|カプセル|캡슐|แคปซูล',
    'glamping': r'glamping|グランピング|글램핑|แกลมปิ้ง|แกลมปิง',
}
THEMES = {
    **{topic: {} for topic in holdout.TOPICS},
    'matcha': {
        'Tea origins or varieties': r'cultivar|single.origin|\borigins?\b|\buji\b|nishio|\byame\b|品種|産地|宇治|西尾|八女|산지|보성|제주산|แหล่งปลูก|สายพันธุ์|อูจิ|varietas',
        'Fresh milling or whisking': r'whisk|stone[- ]?(?:mill|ground)|茶筅|石臼|点て|맷돌|격불|차선|ตีมัทฉะ|แปรงชง|dikocok',
        'Fruit or dessert combinations': r'strawberry|banana|\bube\b|mango|coconut|cheese|parfait|いちご|苺|パフェ|딸기|파르페|치즈|มะพร้าว|สตรอ|pisang|stroberi|kelapa(?! gading)',
        'Sweetness or bitterness': r'bitte[r]|sweet|sugar|甘さ|苦味|甘味|苦い|단맛|쓴맛|달달|หวาน|ขม|manis|pahit|gula',
    },
    'microdramas': {
        'Paying or unlocking episodes': r'coins?\b|unlock|subscription|paywall|paid episodes|課金|有料|コイン|결제|유료|코인|เหรียญ|ปลดล็อก|koin|berbayar|langganan',
        'Free access or advertising': r'\bfree\b|watch ads|無料|広告|무료|광고|ดูฟรี|โฆษณา|gratis|iklan',
        'Public agencies or funding': r'funding|\bIMDA\b|government|subsidy|助成金|自治体|서울시|지원 사업|시정|รัฐบาล|pemerintah',
        'Distribution platforms': r'streaming|platform|配信|プラットフォーム|플랫폼|스트리밍|แพลตฟอร์ม|layanan',
        'Revenge or a hidden identity': r'revenge|secret identity|billionaire|復讐|正体|御曹司|복수|재벌|แก้แค้น|มหาเศรษฐี|balas dendam|miliarder',
        'Production and casting': r'\bcast(?:ing)?\b|\bactor|filmmaker|production|制作|出演|俳優|제작|배우|นักแสดง|ถ่ายทำ|produksi|pemeran',
    },
    'travel': {
        'Short stays and layovers': r'layover|\btransit\b|hourly|day use|early check|\bnap\b|仮眠|時間利用|デイユース|환승|시간제|경유|รายชั่วโมง|ต่อเครื่อง|per jam|singgah',
        'Privacy or noise': r'privacy|private|noise|quiet|soundproof|個室|貸切|騒音|静か|개인실|소음|프라이빗|ส่วนตัว|เสียงดัง|privasi|pribadi|bising',
        'Bags or shared facilities': r'luggage|locker|shower|bathroom|荷物|ロッカー|シャワー|大浴場|짐 보관|샤워|사물함|ฝากกระเป๋า|ห้องน้ำ|kamar mandi|loker',
        'Views or outdoor amenities': r'stargaz|mountain|forest|hot tub|lake|bbq|富士山|星空|絶景|温泉|불멍|바비큐|오션뷰|(?<!รี)วิว|ภูเขา|หมอก|pemandangan|gunung|hutan',
    },
}
COMMENT_SIGNALS = {
    'Questions': r'[?？]|どうやって|어떻게|berapa|gimana|เท่าไหร่',
    'Cost or payment': r'price|cost|expensive|paywall|coins?\b|いくら|値段|高い|課金|가격|비싸|ราคา|แพง|harga|mahal|bayar',
    'Requests for more episodes': r'next (?:part|ep)|part (?:2|two)|続き|次回|다음 ?화|ตอนต่อไป|lanjut|part 2',
    'Recommendations or alternatives': r'recommend|instead|alternative|おすすめ|추천|แนะนำ|rekomendasi',
}

# Research questions are editorial prompts. Only emit a comparison when two
# different markets have matching headlines, independent of their search terms.
ANGLES = {
    'matcha cafe': ('How much control do customers want over sweetness?', {
        'Sweetness control': r'over.sweet|unsweetened|optional sugar|less sugar|sugar.free|甘さ控え|無糖|무가당|덜 달|ไม่หวาน|หวานน้อย|tanpa gula',
        'Choice of tea': r'pick.your.matcha|choose your matcha|single.origin|飲み比べ|品種|말차 비교|pilih matcha',
    }),
    'vertical short drama': ('Who is making microdramas, and what are they using them for?', {
        'Training creators': r'train(?:ing)? .{0,30}(?:makers|creators|talent)|人材育成|교육생|pelatihan',
        'Public communications': r'시정|public awareness|public service campaign|行政広報|kampanye publik',
        'Production support': r'제작지원|制作支援|production grant|production fund|dana produksi',
    }),
    'capsule hotel': ('What do travellers need between flights?', {
        'Short rest or check-in times': r'layover|early morning flight|nap zone|early check.in|仮眠|환승|ต่อเครื่อง|transit sebentar',
        'Showers and luggage': r'shower|luggage|locker|荷物|シャワー|샤워|กระเป๋า|kamar mandi',
        'Airport stays': r'airport|สนามบิน|空港|공항|bandara',
    }),
    'glamping': ('Which parts of a glamping stay get highlighted?', {
        'Privacy': r'\bprivate\b|privacy|貸切|프라이빗|ส่วนตัว|privasi',
        'Landscape': r'forest|mountain|lake|富士山|絶景|오션뷰|ภูเขา|gunung|hutan|pemandangan',
        'Facilities': r'bbq|hot tub|サウナ|温泉|바비큐|สระว่ายน้ำ|kolam renang',
    }),
}


def clean(value):
    return ' '.join(unicodedata.normalize('NFKC', value or '').split())


def matches(text, rules):
    return [label for label, pattern in rules.items() if re.search(pattern, text, re.I)]


def source_url(raw):
    try:
        parts = urlsplit(raw)
        host = (parts.hostname or '').lower().removeprefix('www.')
        if parts.scheme not in ('http', 'https') or not host or parts.username or parts.password:
            return None
        platform = next((s for s in SOCIAL if host == s + '.com' or host.endswith('.' + s + '.com')), 'web')
        if host == 'youtu.be':
            platform = 'youtube'
        path = parts.path.rstrip('/')
        query = parts.query
        if platform == 'youtube':
            video = (parse_qs(query).get('v', [''])[0] if path == '/watch'
                     else path.lstrip('/') if host == 'youtu.be'
                     else path.split('/')[-1] if path.startswith('/shorts/') else '')
            if not re.fullmatch(r'[\w-]{11}', video):
                return None
            return platform, 'https://www.youtube.com/watch?v=' + video
        if platform == 'instagram' and not re.fullmatch(r'/(?:[^/]+/)?(?:reel|p|tv)/[\w-]+', path):
            return None
        if platform == 'tiktok' and not re.fullmatch(r'/@[^/]+/video/\d+', path):
            return None
        if platform == 'reddit':
            post = re.match(r'/r/([\w]+)/comments/(\w+)', path, re.I)
            if not post:
                return None
            path = post[0].lower()
        if platform != 'web':
            host, query = 'www.' + platform + '.com', ''
        else:
            host = parts.netloc
        return platform, urlunsplit((parts.scheme, host, path, query, ''))
    except ValueError:
        return None


def evidence(topic, q, row):
    parsed = source_url(row.get('url', ''))
    if not parsed:
        return None
    site, link = parsed
    if q.source in SOCIAL and site != q.source:
        return None
    title = clean(row.get('title'))
    excerpt = clean(row.get('snippet') or row.get('text'))
    text = (title + ' ' + excerpt).strip()
    if not re.search(SUBJECTS[q.subject], text, re.I):
        return None
    community = link.split('/')[4] if site == 'reddit' else ''
    places = set(matches(text, PLACES))
    if community in COMMUNITIES[q.market] and (not places or places == {q.market}):
        basis = 'local community'
    elif q.market in places:
        basis = 'place mention' if len(places) == 1 else 'multiple places'
    else:
        # Search location and language alone never qualify a result.
        return None
    terms = {label: hit[0] for label, rule in THEMES[topic].items()
             if (hit := re.search(rule, text, re.I))}
    location = 'r/' + community if basis == 'local community' else re.search(PLACES[q.market], text, re.I)[0]
    return dict(url=link, source=site, title=(title or excerpt)[:155], subject=q.subject,
                basis=basis, location=location, themes=terms, date=row.get('date') or row.get('postedAt'))


def comment_counts(rows):
    counts = {name: 0 for name in COMMENT_SIGNALS}
    seen = set()
    for row in rows:
        text = clean(row.get('text')).casefold()
        if not text or text in seen:
            continue
        seen.add(text)
        for label in matches(text, COMMENT_SIGNALS):
            counts[label] += 1
    return {'sample': len(seen), 'signals': {k: v for k, v in counts.items() if v}}
