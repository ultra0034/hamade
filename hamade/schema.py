"""What the admin can edit. Forms, validation and lists are all generated from this file.

Field: (key, label, type, options). Types: text, area, md, date, number, select, image, images, file, video, pdftext, check.
`req` = required. Fields named in `list` are shown as columns in the admin list.
"""
LANGS = {'ja': '日本語サイト', 'en': '英語サイト'}
NEWS_TAGS = {'ja': ['お知らせ', '重要', '製品', 'EMS', '採用', '展示会', 'カレンダー']}      # notices are published in Japanese only
SECTIONS = {'ja': [('company', '会社情報'), ('products', '製品情報'), ('recruit', '採用情報'), ('other', 'その他')],
            'en': [('company', 'About'), ('products', 'Products'), ('recruit', 'Careers'), ('other', 'Other')]}
ICONS = ['squid', 'bulb', 'rod', 'fish', 'shell', 'drop', 'chip', 'box']


def f(key, label, type_='text', **o):
    return {'key': key, 'label': label, 'type': type_, **o}


KINDS = {
    'news': {
        'label': 'お知らせ', 'list': ['date', 'tag', 'title', 'file'], 'auto_slug': True, 'order': 'date',
        'path': '/news/{slug}/', 'only': 'ja',
        'fields': [
            f('title', 'タイトル', req=1),
            f('date', '掲載日', 'date', req=1),
            f('tag', '分類', 'select', options='tags'),
            f('pinned', 'トップページ上部に固定', 'check'),
            f('file', 'お知らせPDF', 'file',
              hint='PDFだけで掲載できます。サイト上で閲覧・ダウンロードできます。'),
            f('file_text', 'PDFのテキスト', 'pdftext', source='file',
              hint='PDFを選ぶと自動入力されます。誤りがあれば修正してください。サイトではPDFと一緒に表示されます。'),
            f('body', '本文（任意）', 'md'),
            f('seo_desc', '検索用説明文（空欄で自動）', 'area'),
        ]},
    'product': {
        'label': '製品', 'list': ['image', 'name', 'category'], 'path': '/products/{category}/{slug}/',
        'fields': [
            f('name', '製品名', req=1),
            f('category', '製品分野', 'select', options='category', req=1),
            f('group', '小分類（例: 漁灯）'),
            f('summary', '概要', 'area'),
            f('image', 'メイン画像', 'image'),
            f('gallery', '追加画像', 'images'),
            f('body', '詳細説明', 'md'),
            f('specs', '仕様表', 'area', hint='1行1項目、列は | で区切ります。例: 電源 | AC200V'),
            f('file', 'カタログPDF', 'file'),
            f('seo_desc', '検索用説明文（空欄で自動）', 'area'),
        ]},
    'category': {
        'label': '製品分野', 'list': ['name', 'tag'], 'path': '/products/{slug}/',
        'fields': [
            f('name', '分野名', req=1),
            f('summary', '一覧用の概要', 'area'),
            f('lead', '詳細ページのリード文', 'area'),
            f('tag', 'ラベル'),
            f('icon', 'アイコン', 'select', options=[(i, i) for i in ICONS]),
            f('image', '画像', 'image'),
            f('body', '詳細説明', 'md'),
            f('file', 'PDF資料', 'file'),
            f('seo_desc', '検索用説明文（空欄で自動）', 'area'),
        ]},
    'page': {
        'label': '固定ページ', 'list': ['title', 'section'], 'path': '/{slug}/',
        'fields': [
            f('title', 'タイトル', req=1),
            f('title_en', '英語見出し'),
            f('section', 'メニュー', 'select', options='sections', req=1),
            f('lead', 'リード文', 'area'),
            f('image', 'メイン画像', 'image'),
            f('pinned', 'トップ上部にお知らせとして表示', 'check'),
            f('body', '本文', 'md'),
            f('file', '添付PDF', 'file'),
            f('seo_desc', '検索用説明文（空欄で自動）', 'area'),
        ]},
    'faq': {
        'label': 'よくあるご質問', 'list': ['question'], 'auto_slug': True, 'path': '/faq/',
        'fields': [
            f('question', '質問', req=1),
            f('answer', '回答', 'md', req=1, hint='最初の一文で結論を答えると、検索やAIの回答に引用されやすくなります。'),
        ]},
    'history': {
        'label': '沿革', 'list': ['year', 'events'], 'auto_slug': True, 'order': 'year', 'path': '/history/',
        'fields': [
            f('year', '西暦', 'number', req=1),
            f('era', '和暦'),
            f('events', '出来事', 'area', req=1, hint='1行1件。受賞は行頭に * を付けます。'),
            f('flag', 'ラベル'),
        ]},
}
SETTINGS = [
    f('company', '会社名', req=1),
    f('hero_lead', 'トップ見出し'),
    f('hero_title', '動画上のコピー'),
    f('hero_em', '強調コピー'),
    f('hero_video', 'トップ動画 (MP4)', 'video'),
    f('chapters', 'スクロール紹介', 'area', hint='1行: 背景文字 | 小見出し | 見出し | 説明 | 数値 | 数値の説明 | 画像URL'),
    f('note', 'トップの注記'),
    f('chips', 'タグ（1行1件）', 'area'),
    f('message', 'メッセージ（1行1段落）', 'area'),
    f('numbers', '数字で見るHAMADE', 'area', hint='1行: ラベル | 数値 | 単位'),
    f('badges', '受賞バッジ（1行1件）', 'area'),
    f('contact_body', 'お問い合わせページの案内', 'md'),
    f('address', '住所', 'area'),
    f('tel', '電話'),
    f('fax', 'FAX'),
    f('hours', '受付時間'),
    f('description', '検索用説明文', 'area'),
    f('og_image', 'SNS共有画像', 'image'),
    f('google_verify', 'Google Search Console 認証コード'),
]
