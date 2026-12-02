# 한국 웹 폰트 선정 가이드

예약·쇼핑·업무 화면에서는 **기존 제품 글꼴과 Pretendard 또는 SUIT**로 같은 카드 한 장을 조판해 보세요. 가격의 숫자와 ‘원’이 한 덩어리로 읽히고, 작은 버튼에서도 받침이 뭉치지 않는 쪽을 고릅니다. 잡지·전시처럼 제목의 인상이 중요한 화면에서는 **마루 부리나 Noto Serif KR**를 제목과 첫 문단에 대입해 보세요. 같은 화면에서도 메뉴와 결제 버튼에는 기존 고딕을 유지할 수 있습니다.

![Pretendard, SUIT, Noto Serif KR로 같은 제목·본문·받침·가격·버튼을 조판한 견본](../plugins/genscaff/skills/genscaff/assets/calibration/korean-type-specimen.webp)

위 견본의 제목은 세 열 모두 24px·700, 본문은 16px·400입니다. 같은 폭에서 Pretendard와 SUIT는 첫 줄에 ‘조건에서’까지 들어가고 Noto Serif KR는 ‘같은’에서 줄이 바뀝니다. 실제 문단과 버튼을 같은 폭에 놓아야 이런 차이를 확인할 수 있습니다.

견본에는 Pretendard 1.3.9, SUIT 2.0.5, Noto Serif KR 2.003-H1을 사용했습니다. 브라우저에서 각 서체의 실제 렌더링을 확인했고, 스킬에는 결과를 WebP로 담았습니다. [Pretendard 원본](https://github.com/orioncactus/pretendard/releases/tag/v1.3.9) · [SUIT 원본](https://github.com/sun-typeface/SUIT/releases/tag/v2.0.5) · [Noto Serif KR 원본](https://fonts.google.com/noto/specimen/Noto+Serif+KR)

## 한국 사이트에서 실제로 그린 글꼴

2026년 12월 2일, Windows 11의 Chromium 149에서 한국어 설정과 1366 × 900 CSS 픽셀로 공개 페이지를 열었습니다. 요소의 CSS 선언과 Chrome의 `CSS.getPlatformFontsForNode` 결과를 대조했습니다. 아래 굵기는 CSS 값이고, 실제 서체 이름은 브라우저가 그 요소의 글자에 사용했다고 보고한 이름입니다. 직접 확인하려면 Chrome 개발자 도구에서 텍스트 요소를 선택한 뒤 **Elements → Computed → Rendered Fonts**를 엽니다. 관찰 범위는 공개 페이지 여섯 곳입니다. 국내 시장 점유율과 사람의 미적 선호는 측정하지 않았습니다. [Chrome의 실제 렌더링 글꼴 확인 방법](https://developer.chrome.com/docs/devtools/rendering/apply-effects#disable-local-fonts)

| 페이지와 요소 | 실제 서체와 크기 | 선정에 참고할 점 |
| --- | --- | --- |
| 교보문고 일간 베스트의 가격 숫자와 ‘장바구니’ | 가격 `16,650`은 Pretendard Bold 16px·700, 버튼은 Pretendard Medium 14px·500 | 한 가족 안에서 금액은 더 굵게, 조작은 한 단계 가볍게 두었습니다. [교보문고 일간 베스트](https://store.kyobobook.co.kr/bestseller/online/daily) |
| 당근 SEED 문서의 ‘회사 소개’ 링크 | Pretendard Variable Medium 14px·500 | 문서 사이트에서 실제 내려받은 서체입니다. SEED의 제품용 기본 스택은 플랫폼 글꼴도 고려하며, Windows에서 Pretendard를 쓰려면 별도 로드가 필요하다고 명시합니다. [SEED 문서](https://seed-design.io/) · [공식 폰트 지침](https://seed-design.io/react/getting-started/styling/fonts) |
| KRDS 메인의 대표 제목과 소개 문단 | Pretendard GOV Bold 44px·700, Regular 22px·400 | 화면 머리말의 22px는 해당 요소의 값입니다. KRDS 표준형의 기본 크기는 17px이며, 국문과 영문 모두 GOV를 사용합니다. [KRDS 메인](https://www.krds.go.kr/html/site/index.html) · [타이포그래피 기준](https://www.krds.go.kr/html/site/style/style_03.html) |
| 토스 한국어 홈의 대표 제목 | Toss Product Sans OTF Bold 60px·700 | 큰 글씨에서 드러나는 브랜드 서체의 사례입니다. 외부 프로젝트에서 쓸 수 있는 공개 웹폰트 라이선스는 이번 자료에서 확인되지 않았습니다. [토스](https://toss.im/) |
| 네이버 글꼴 모음의 마루 부리 소개 제목과 설명 문단 | 제목은 MaruBuriOTF Regular 50px·400, 설명은 NanumBarunGothicOTF 16px·400 | 부리체로 제목의 인상을 잡고 고딕으로 설명을 읽게 하는 조합입니다. 네이버의 글꼴 소개 페이지에서 관찰했습니다. [네이버 글꼴 모음](https://hangeul.naver.com/font) |
| 브런치스토리에 실린 글 한 편의 한국어 본문 | 본문 일부는 CSS 14.67px·400이고 실제 글자는 NotoSansKR-Light로 그려졌습니다. | 긴 글을 고딕으로 조판한 사례입니다. 굵기 숫자와 실제 폰트 파일이 가진 이름을 함께 확인할 수 있습니다. [브런치스토리 게시글](https://brunch.co.kr/@hyeonsig/1) |

한글·영문을 나란히 쓸 때는 실제 크기와 굵기의 균형도 선택 기준입니다. 2024년 우아콘 사이트 제작자는 Interop에서 Inter와 본고딕 한글을 결합하고 한글의 크기와 굵기를 조정한 이유를 기록했습니다. 대문자가 섞인 행사명이나 `A-108 / 11:40` 같은 문구로 두 문자 체계가 한 줄에서 어떻게 보이는지 확인할 만한 사례입니다. [우아한형제들 제작기](https://techblog.woowahan.com/20142/)

## 화면에 적용하는 순서

1. **실제 문구로 후보를 좁힙니다.** 기존 브랜드 서체·디자인 시스템과 제공된 글꼴 파일부터 확인합니다. 열려 있는 역할에만 대안을 대입합니다. 예약이라면 제목, 금액, 긴 버튼을 고르고 잡지라면 제목과 서너 줄의 본문을 고릅니다. 두 안의 문구·너비·크기·굵기·행간을 먼저 맞춥니다.
2. **작은 글자와 혼합 문자를 읽습니다.** `읽은 책 12권`의 받침, `18,900원`의 숫자와 단위, `JB-1108`의 숫자 1을 봅니다. 제품 코드에 쓰이는 경우 `O0`와 `I1l`도 비교합니다. 표의 금액은 오른쪽을 맞추고, 같은 폭의 숫자가 필요하면 해당 서체의 `tabular-nums` 지원을 실제 열에서 확인합니다.
3. **글자 간격은 역할별로 다듬습니다.** 신규 UI 본문은 1rem, 보통 자간, 1.5~1.65배 행간에서 시작할 수 있습니다. 여러 줄에서 받침과 다음 줄 윗부분이 붙으면 행간을 늘립니다. 제목은 짧은 어절이 잘리는지, 본문은 줄 끝 공백이 지나치게 커지는지 봅니다. `word-break: keep-all`은 필요한 제목이나 라벨에 시험하고 긴 이름·식별자는 `overflow-wrap: anywhere` 등으로 줄이 넘어갈 여지를 둡니다. [W3C 한글 조판 자료](https://www.w3.org/TR/klreq/) · [CSS 줄바꿈 규칙](https://www.w3.org/TR/css-text-3/#word-break-property)
4. **모바일과 대체 글꼴로 결정합니다.** 가장 좁은 지원 폭에서 정상 로드와 웹폰트 요청을 차단한 새 방문을 비교합니다. 한글과 숫자를 실제로 그린 서체, 가격·단위의 줄바꿈, 버튼 문구·초점, 글자를 키웠을 때의 잘림을 확인합니다. 열 맞춤이나 버튼 너비가 원인이면 레이아웃을 조정합니다. 선택 근거는 ‘320px에서도 수령일 변경 버튼의 마지막 글자가 보인다’처럼 화면에서 다시 확인할 수 있는 문장으로 남깁니다.

**스킬 적용 예시.** 독립 에이전트가 Quick으로 오프라인 서점의 수령 예약 카드를 다듬었습니다. 카드에 포함된 SUIT 파일은 `SUIT Variable`로 등록돼 있었으나 본문은 `SUIT`를 찾고 있었습니다. 에이전트가 이름을 맞추고 버튼이 가용 폭에 따라 줄을 바꿀 수 있게 했습니다. 수정 후 320·390·1024px에서 글자 크기 100%와 200%(루트 크기 조절), 웹폰트 정상·차단을 조합한 12개 조건을 독립 Chromium에서 확인했습니다. 정상일 때는 SUIT, 차단하면 맑은 고딕이 그려졌습니다. 모든 조건에서 18,900원과 버튼이 겹치지 않았고, 키보드로 수령일을 바꾸면 원래 버튼에 초점이 돌아왔습니다. 실제 키오스크 기기는 시험하지 않았습니다.

## 배포할 때

Pretendard와 SUIT는 UI 고딕 후보이고, Noto Serif KR와 마루 부리는 부리체 후보입니다. 배포본의 CSS family 이름, 지원하는 굵기와 한글 범위를 확인합니다. 예를 들어 Pretendard와 SUIT의 가변 배포판은 각각 `"Pretendard Variable"`과 `"SUIT Variable"`을 사용합니다. 네트워크 제한이 있는 제품은 허용된 로컬 파일이나 시스템 글꼴을 우선하고, 웹에서는 실제 화면이 요청한 WOFF2 파일 수와 전송량을 보고 서브셋 또는 필요한 굵기를 선택합니다. [Pretendard 공식 배포](https://github.com/orioncactus/pretendard) · [SUIT 공식 배포](https://github.com/sun-typeface/SUIT) · [웹폰트 전송 가이드](https://web.dev/learn/performance/optimize-web-fonts)

글꼴 파일을 동봉할 때는 해당 배포본의 저작권 고지·라이선스를 함께 보존합니다. Pretendard, SUIT, Noto Serif KR에는 각각 SIL Open Font License 1.1 원문이 있고, 네이버도 마루 부리의 사용·재배포 조건을 게시합니다. [Pretendard 라이선스](https://github.com/orioncactus/pretendard/blob/main/LICENSE) · [SUIT 라이선스](https://github.com/sun-typeface/SUIT/blob/main/LICENSE) · [Noto Serif KR 라이선스](https://github.com/google/fonts/blob/main/ofl/notoserifkr/OFL.txt) · [네이버 글꼴 라이선스](https://help.naver.com/service/30016/contents/18088?osType=PC)

Genscaff는 한국어 UI의 글꼴을 정하거나 기존 한글 컴포넌트의 서체·혼합 문자·대체 글꼴을 수정할 때 이 기준을 적용합니다. Quick 작업은 해당 컴포넌트에서 확인합니다. [배포 스킬의 선정 절차와 CSS 예시](../plugins/genscaff/skills/genscaff/references/korean-web-typography.md)
