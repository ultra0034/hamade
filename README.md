# HAMADE 홈페이지 + 관리자

株式会社 東和電機製作所(HAMADE) 홈페이지 리뉴얼. 일본어·영어 사이트와 관리자를 한 서버로 제공합니다.

## 실행

Python 3.10 이상이 필요합니다.

```bash
pip install -r requirements.txt
```

```bash
python3 server.py --port 8000
```

- 사이트: http://localhost:8000/ (영어는 `/en/`)
- 관리자: http://localhost:8000/admin/

처음 실행하면 `content/seed.json`의 내용으로 DB를 만들고 `admin` 비밀번호를 터미널에 한 번 출력합니다. 직접 정하려면 `HAMADE_ADMIN_PASSWORD`를 지정하세요. 이후 내용은 모두 `data/`에 저장되므로 **`data/` 폴더를 백업**하면 됩니다. `seed.json`을 고쳐도 이미 만들어진 DB에는 반영되지 않습니다.

## 관리자에서 할 수 있는 일

| 메뉴 | 내용 |
| --- | --- |
| 공지사항 | PDF를 올리면 본문 텍스트를 자동 추출. 사이트에서 PDF와 텍스트를 함께 표시 |
| 제품·제품 분야 | 사진, 사양표, 카탈로그 PDF |
| 페이지·연혁·FAQ | 본문 편집, 카드·숫자 강조 블록, 미리보기 |
| 문의함 | 문의 확인, 처리 상태와 메모 |
| 사이트 설정 | 메인 문구·영상, 연락처, SNS 공유 이미지, 서치 콘솔 인증 코드 |
| 계정 | 비밀번호 변경, 편집자 추가 |

일본어와 영어 내용은 각각 따로 편집합니다. 공지사항은 일본어로만 운영하며, 영어 사이트의 News 메뉴는 일본어 공지로 연결됩니다. 영어로도 알려야 할 공지는 영어 '페이지'로 만들고 '메인 화면 상단에 알림으로 표시'를 켜세요. 관리자 화면은 한국어·일본어를 지원합니다. 스캔 이미지로 만든 PDF에는 글자가 없어 텍스트가 추출되지 않으니 직접 입력해야 합니다.

## 언어 감지

`/`에 접속하면 브라우저 언어가 일본어일 때 일본어, 그 외에는 `/en/`으로 이동합니다. 사용자가 고른 언어는 쿠키로 기억합니다. 하위 페이지는 주소 그대로 보여줍니다.

## 검색·AI 검색 최적화

- 페이지별 title·description·canonical·hreflang·OG
- JSON-LD: Organization, WebSite, Product, ItemList, NewsArticle, FAQPage, BreadcrumbList
- `/sitemap.xml`, `/robots.txt`, `/llms.txt` 자동 생성
- 옛 사이트 주소는 `content/redirects.json`에 따라 301 이동

서치 콘솔은 공개 후 인증 코드를 사이트 설정에 넣고 `sitemap.xml`을 제출하면 됩니다.

## 운영 환경 변수

HTTPS 리버스 프록시(nginx, Caddy 등) 뒤에서 실행하세요.

| 변수 | 설명 |
| --- | --- |
| `HAMADE_ORIGIN` | 공개 주소. 예: `https://towa-denki.co.jp` (canonical·사이트맵에 사용) |
| `HAMADE_HTTPS=1` | 쿠키를 HTTPS 전용으로 |
| `HAMADE_TRUST_PROXY=1` | 프록시가 넘긴 접속자 IP 사용 |
| `HAMADE_DEMO=1` | 비밀번호 없이 누구나 관리자 사용. **데모 전용, 실제 운영에서는 절대 켜지 마세요** |
| `HAMADE_NOINDEX=1` | 시험용 사이트를 검색 결과에서 제외 |
| `HAMADE_DATA` | DB·업로드 저장 위치 (기본 `data/`) |

## 시험 배포

- **화면만 (GitHub Pages)**: 아래 명령으로 공개 페이지를 `preview/`에 내보냅니다. 관리자 체험판(`preview/admin/`)도 들어 있지만 저장과 문의 전송은 되지 않습니다.
- **관리자 포함 (Render)**: `render.yaml`로 배포합니다. 시험용 설정이라 재시작하면 관리자에서 바꾼 내용이 사라집니다. 실제 운영에는 영구 디스크를 붙이고 `HAMADE_DATA`를 그 경로로 지정하세요.

```bash
python3 tools/export.py
```

## 도식 애니메이션

イカ釣り機 설명 도식은 `static/anim/*.svg`이며 `tools/animations.py`로 만듭니다. 글의 이미지 주소에 이 SVG를 넣으면 반복 재생되고, 누르면 멈춥니다. 동작 줄이기를 설정한 사용자에게는 멈춘 상태로 보입니다.

## 테스트

```bash
python3 -m unittest
```
