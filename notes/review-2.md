# 문제 2 코드 리뷰 — review-diff (baseline-2 이후, 커밋 전 변경)

판정: **필수 수정 없음.** 바뀐 앱 파일은 검증 기준 「수정 파일」 4개(catalog/pricing.py 새 파일 · catalog/shop_views.py · catalog/templatetags/member.py · templates/partials/header_extra.html)뿐이고, 회귀 4/4 · 재현 3/3 통과, 측정상 다섯 화면이 할인율 설정을 따른다.

## 확인한 결과

| 확인할 것 | 결과 | 근거 |
|---|---|---|
| 1. 약속한 범위 — 「수정 파일」 4개만 바뀌었나 | 지킴 | `git diff baseline-2 --name-only` → shop_views.py · member.py · header_extra.html · notes/FEATURE_MAP.md, 새 파일 catalog/pricing.py. notes/는 참여자 몫 |
| 1. 테스트 · 검증 기준 · 검증 도구 · 설정은 그대로인가 | 그대로 | `git diff baseline-2 --name-only -- catalog/tests harness bakery docs` 비어 있음. bakery/settings.py 그대로(제약 3) |
| 2. 「영향 범위」 기능마다 테스트가 통과하나 | 통과 | `check.py 2`: 테스트 없는 기능 0개, 회귀 4/4(★P1~P4), test_2_ids.py 3/3 |
| 2. 공용 파일 변경 → 전체 테스트 | 문제 2 관련 실패 없음 | `manage.py test` 35개 중 실패 3개는 모두 문제 3 재현(C1 · C2) — 고치기 전이라 정상 |
| 2. 제약 1 · 2 | 지킴 | 설정 참조 catalog/pricing.py:13 한 곳, 뷰 · 템플릿에 `0.9` · `10%` 없음, 버림 규칙은 pricing.py에만. 측정 setting_reads 1 · literals 0 |
| 2. 제약 4 | 지킴 | templates/catalog/*.html 그대로, 배너 「골드 회원 N% 할인」 형식 그대로 |
| 2. 테스트 데이터에 맞춘 분기 · 상수 | 없음 | 일반식 `price * (100 - rate) // 100` 후 단위 미만 버림(pricing.py:21-25) |
| 3. 완료 조건 ① 모든 화면 P1~P4대로 같은 금액 | 충족 | 재현 C1 통과, after: 목록 · 상세 · 장바구니 3,910원, 합계 · 주문 7,820원 (전: 장바구니 3,920원 / 7,840원) |
| 3. 완료 조건 ② 설정 한 곳만 바꾸면 다섯 화면이 따라감 | 충족 | 재현 G1 · G2 통과, 설정 반영 5/5 · 설정 참조 1 · 하드코딩 0 · 15%로 바꿀 곳 1 (전: 2/5 · 2 · 3 · 4) |

## 지적

| 구분 | 파일:줄 | 내용 | 고칠 방법 |
|---|---|---|---|
| 필수 수정 | 없음 | 없음 | 없음 |
| 참고 | catalog/pricing.py:13 | 고치기 전 `[tier]`(없는 등급이면 KeyError)에서 `.get(tier, 0)`(없는 등급이면 정가)로 바뀜. 등급은 set_tier가 basic · gold만 받아 화면 동작은 같다 | 의도한 동작이면 그대로. 설정 누락을 드러내려면 `[tier]`로 |
| 참고 | harness/results/2/measure-after.json | 측정의 changed_files에 untracked 새 파일 catalog/pricing.py가 빠져 있다 | 커밋 때 함께 add |
| 참고 | templates/partials/header_extra.html:11 | 공용 템플릿 변경 → 마지막에 check.py all 확인 | 확인함: check.py all 문제 1 · 2 통과(문제 3 재현은 수정 전) |
