"""Phase 2 inputs only. No keyword themes, hypotheses or new decision rules."""

TOPICS = {
    'running': ('Running clubs', [
        ('running club', 'ランニングクラブ', '러닝크루', 'ชมรมวิ่ง', 'komunitas lari'),
    ]),
    'blindboxes': ('Blind boxes', [
        ('blind box', 'ブラインドボックス', '블라인드 박스', 'กล่องสุ่ม', 'blind box'),
    ]),
    'coworking': ('Coworking spaces', [
        ('coworking space', 'コワーキングスペース', '코워킹 스페이스', 'โคเวิร์กกิ้งสเปซ', 'coworking space'),
    ]),
}
# Literal translations and spelling variants only identify what was requested.
SUBJECTS = {
    'running club': r'\brun(?:ning)?[\s-]*(?:club|crew|group)s?\b|ランニングクラブ|러닝\s*크루|ชมรมวิ่ง|komunitas lari',
    'blind box': r'\bblind[\s-]*box(?:es)?\b|ブラインドボックス|블라인드\s*박스|กล่องสุ่ม',
    'coworking space': r'\bco[\s-]?working\b|コワーキング|코워킹\s*스페이스|โคเวิร์กกิ้งสเปซ',
}
THREADS = (3, 10)
