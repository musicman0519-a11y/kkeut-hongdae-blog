# 메인 배너: 3인 사진 + 글이 겹치지 않는 레이아웃 (2026-12-12)

## 배경
- 새 사진(원장+직원 2명, 태블릿, 1261×840)은 세 사람이 화면 가운데를 채운다.
- 지금 히어로는 사진 위에 왼쪽→오른쪽 흰 그라데이션을 덮고 글을 얹는 구조라, 이 사진에선 왼쪽 직원 얼굴이 가려진다(사용자 판단: 안 어울림).
- 원본: `drafts/photos/hero-trio-src.png`. 미리보기: `kkeut_seo_site/_preview-hero-a.html`(분할), `_preview-hero-b.html`(전면+아래 띠). 둘 다 git 제외.

## 후보
- **A. 좌우 분할(추천)**: 왼쪽 46% pinksoft 바탕에 글, 오른쪽 54% 사진(object-cover, 초점 50% 30%). 사진 위에 글을 얹지 않는다. 사진 왼쪽 가장자리만 18% 폭으로 pinksoft 로 살짝 녹여 경계를 부드럽게. 모바일은 글 → 4:3 사진 순으로 세로 배치.
- B. 전면 사진 + 아래쪽 흰 띠: 글이 사진 아래 영역에 걸치는데, 이 사진은 얼굴이 세로 중앙에 있어 데스크톱에서 얼굴 위로 띠가 올라온다. 탈락 권고.

## 사용자 결정 필요
1. A 로 갈지.
2. 모바일 순서: 글 먼저(현재 미리보기) / 사진 먼저.
3. 사진 왼쪽 가장자리 녹임(18%)을 둘지, 칼같이 자를지.

## 조각 (각 조각 뒤 보고 → "계속")
- [x] 1. `scripts/theme/banner_photo.py` 에 `--layout split` 추가: hero.webp/jpg/hero-m.webp 생성은 그대로, 마크업만 분할 구조(`<picture data-slot="hero">` 가 오른쪽 칸 안에 들어감)로 바꾸고 preload 갱신. 멱등 유지.
- [x] 2. index.html 히어로를 분할 구조로 교체(새 Tailwind 클래스 → `node scripts/theme/tailwind_extract.js` 재생성, 미리보기의 인라인 `<style>` 은 쓰지 않음). 글 블록(h1·문구·01~03·버튼)은 바이트 그대로 유지.
- [x] 3. 검증: `check_theme.py check` → 필요 시 `baseline`, `shot.js` 1440/390, `metrics.js` 로 LCP 전후 비교(사진이 배경이 아니라 칸 안 `<img>` 라 LCP 대상은 같음).
- [x] 4. `_preview-*` 삭제, 커밋·푸시는 요청 시.
