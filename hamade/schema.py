"""What the admin can edit. Forms, validation and lists are all generated from this file.

Field: (key, (ko, ja) label, type, options). Types: text, area, md, date, number, select, image, images, file, video, pdftext, check.
`req` = required. Fields named in `list` are shown as columns in the admin list.
"""
LANGS = {'ja': ('일본어 사이트', '日本語サイト'), 'en': ('영어 사이트', '英語サイト')}
NEWS_TAGS = {'ja': ['お知らせ', '重要', '製品', 'EMS', '採用', '展示会', 'カレンダー']}      # notices are published in Japanese only
SECTIONS = {'ja': [('company', '会社情報'), ('products', '製品情報'), ('recruit', '採用情報'), ('other', 'その他')],
            'en': [('company', 'About'), ('products', 'Products'), ('recruit', 'Careers'), ('other', 'Other')]}
ICONS = ['squid', 'bulb', 'rod', 'fish', 'shell', 'drop', 'chip', 'box']


def f(key, ko, ja, type_='text', **o):
    return {'key': key, 'label': (ko, ja), 'type': type_, **o}


KINDS = {
    'news': {
        'label': ('공지사항', 'お知らせ'), 'list': ['date', 'tag', 'title', 'file'], 'auto_slug': True, 'order': 'date',
        'path': '/news/{slug}/', 'only': 'ja',
        'fields': [
            f('title', '제목', 'タイトル', req=1),
            f('date', '게시일', '掲載日', 'date', req=1),
            f('tag', '분류', '分類', 'select', options='tags'),
            f('pinned', '메인 화면 상단에 고정', 'トップページ上部に固定', 'check'),
            f('file', '공지 PDF', 'お知らせPDF', 'file',
              hint=('PDF만 올려도 공지가 완성됩니다. 사이트에서 바로 보기·다운로드가 됩니다.',
                    'PDFだけで掲載できます。サイト上で閲覧・ダウンロードできます。')),
            f('file_text', 'PDF 텍스트', 'PDFのテキスト', 'pdftext', source='file',
              hint=('PDF를 올리면 자동으로 채워집니다. 잘못 읽힌 부분은 여기서 고치세요. 사이트에서 PDF와 함께 표시됩니다.',
                    'PDFを選ぶと自動入力されます。誤りがあれば修正してください。サイトではPDFと一緒に表示されます。')),
            f('body', '본문 (선택)', '本文（任意）', 'md'),
            f('seo_desc', '검색 설명문 (비우면 자동)', '検索用説明文（空欄で自動）', 'area'),
        ]},
    'product': {
        'label': ('제품', '製品'), 'list': ['image', 'name', 'category'], 'path': '/products/{category}/{slug}/',
        'fields': [
            f('name', '제품명', '製品名', req=1),
            f('category', '제품 분야', '製品分野', 'select', options='category', req=1),
            f('group', '소분류 (예: 漁灯)', '小分類（例: 漁灯）'),
            f('summary', '한 줄 소개', '概要', 'area'),
            f('image', '대표 이미지', 'メイン画像', 'image'),
            f('gallery', '추가 이미지', '追加画像', 'images'),
            f('body', '상세 설명', '詳細説明', 'md'),
            f('specs', '사양표', '仕様表', 'area', hint=(
                '한 줄에 한 항목, 칸은 | 로 구분합니다. 예: 電源 | AC200V', '1行1項目、列は | で区切ります。例: 電源 | AC200V')),
            f('file', '카탈로그 PDF', 'カタログPDF', 'file'),
            f('seo_desc', '검색 설명문 (비우면 자동)', '検索用説明文（空欄で自動）', 'area'),
        ]},
    'category': {
        'label': ('제품 분야', '製品分野'), 'list': ['name', 'tag'], 'path': '/products/{slug}/',
        'fields': [
            f('name', '분야명', '分野名', req=1),
            f('summary', '카드용 짧은 소개', '一覧用の概要', 'area'),
            f('lead', '상세 페이지 소개', '詳細ページのリード文', 'area'),
            f('tag', '강조 라벨', 'ラベル'),
            f('icon', '아이콘', 'アイコン', 'select', options=[(i, i) for i in ICONS]),
            f('image', '이미지', '画像', 'image'),
            f('body', '상세 설명', '詳細説明', 'md'),
            f('file', 'PDF 자료', 'PDF資料', 'file'),
            f('seo_desc', '검색 설명문 (비우면 자동)', '検索用説明文（空欄で自動）', 'area'),
        ]},
    'page': {
        'label': ('페이지', '固定ページ'), 'list': ['title', 'section'], 'path': '/{slug}/',
        'fields': [
            f('title', '제목', 'タイトル', req=1),
            f('title_en', '영문 큰 제목', '英語見出し'),
            f('section', '메뉴 위치', 'メニュー', 'select', options='sections', req=1),
            f('lead', '소개 문구', 'リード文', 'area'),
            f('image', '대표 이미지', 'メイン画像', 'image'),
            f('pinned', '메인 화면 상단에 알림으로 표시', 'トップ上部にお知らせとして表示', 'check'),
            f('body', '본문', '本文', 'md'),
            f('file', '첨부 PDF', '添付PDF', 'file'),
            f('seo_desc', '검색 설명문 (비우면 자동)', '検索用説明文（空欄で自動）', 'area'),
        ]},
    'faq': {
        'label': ('FAQ', 'よくあるご質問'), 'list': ['question'], 'auto_slug': True, 'path': '/faq/',
        'fields': [
            f('question', '질문', '質問', req=1),
            f('answer', '답변', '回答', 'md', req=1, hint=(
                '첫 문장에서 바로 결론을 답하면 검색·AI 답변에 인용되기 쉽습니다.', '最初の一文で結論を答えると、検索やAIの回答に引用されやすくなります。')),
        ]},
    'history': {
        'label': ('연혁', '沿革'), 'list': ['year', 'events'], 'auto_slug': True, 'order': 'year', 'path': '/history/',
        'fields': [
            f('year', '연도', '西暦', 'number', req=1),
            f('era', '일본 연호', '和暦'),
            f('events', '내용', '出来事', 'area', req=1, hint=(
                '한 줄에 한 건. 수상은 줄 앞에 * 를 붙입니다.', '1行1件。受賞は行頭に * を付けます。')),
            f('flag', '강조 라벨', 'ラベル'),
        ]},
}
SETTINGS = [
    f('company', '회사명', '会社名', req=1),
    f('hero_lead', '메인 첫 문구', 'トップ見出し'),
    f('hero_title', '메인 영상 위 문구', '動画上のコピー'),
    f('hero_em', '메인 강조 문구', '強調コピー'),
    f('hero_video', '메인 영상 (MP4)', 'トップ動画 (MP4)', 'video'),
    f('chapters', '스크롤 소개 섹션', 'スクロール紹介', 'area', hint=(
        '한 줄에: 배경 글자 | 작은 제목 | 제목 | 설명 | 큰 숫자 | 숫자 설명 | 이미지 주소', '1行: 背景文字 | 小見出し | 見出し | 説明 | 数値 | 数値の説明 | 画像URL')),
    f('note', '메인 하단 주석', 'トップの注記'),
    f('chips', '메인 태그 (한 줄에 하나)', 'タグ（1行1件）', 'area'),
    f('message', '대표 메시지 (한 줄에 한 문단)', 'メッセージ（1行1段落）', 'area'),
    f('numbers', '숫자로 보는 HAMADE', '数字で見るHAMADE', 'area', hint=(
        '한 줄에: 라벨 | 숫자 | 단위', '1行: ラベル | 数値 | 単位')),
    f('badges', '수상 배지 (한 줄에 하나)', '受賞バッジ（1行1件）', 'area'),
    f('contact_body', '문의 페이지 안내', 'お問い合わせページの案内', 'md'),
    f('address', '주소', '住所', 'area'),
    f('tel', '전화', '電話'),
    f('fax', 'FAX', 'FAX'),
    f('hours', '접수 시간', '受付時間'),
    f('description', '검색엔진 설명문', '検索用説明文', 'area'),
    f('og_image', 'SNS 공유 이미지', 'SNS共有画像', 'image'),
    f('google_verify', 'Google 서치 콘솔 인증 코드', 'Google Search Console 認証コード'),
]
