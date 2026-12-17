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

---

# 두 번째 리뷰 — code-review(Matt Pocock), 범위 baseline-2...fixed-2

결론: **필수 수정 없음.** Spec 지적 0건, Standards 확실한 위반 0건, 참고 3건. 커밋 `bd24279 문제 2 수정` 1개, 앱 파일 4개가 원인 분석 「수정 파일」과 같다. `check.py 2`: 회귀 4/4 · 재현 3/3 · 테스트 없는 기능 0개.

- Spec(docs/request-2.md · rules-2.md · CONTRACT-2.md): P1~P4를 `catalog/pricing.py:16-25` 정수 계산 하나로 모았고 목록 · 상세 · 장바구니 · 주문이 모두 이 함수를 부른다(shop_views.py:17,63,82 · member.py:18). 배너는 설정의 할인율을 출력한다. 15%면 3,690원으로 규칙과 같다. 제약 1~4 지킴.
- Standards(CLAUDE.md): 확정한 수정 파일만 고침, 할인 숫자 · 데이터 맞춤 분기 없음, 금지 파일 그대로.

| 구분 | 축 | 파일:줄 | 내용 | 고칠 방법 |
|---|---|---|---|---|
| 필수 수정 | - | 없음 | 없음 | 없음 |
| 참고 | Standards(판단) | catalog/pricing.py:13 | `.get(tier, 0)` — 설정에서 등급 키가 빠지면 오류 없이 0%(정가 · 「골드 회원 0% 할인」). 지금은 set_tier가 TIERS로 거르고 설정에 두 등급이 다 있어 동작 문제 없음. review-diff 참고와 같은 내용 | 설정 오류를 드러내려면 `[tier]`로. 기본값을 두려면 의도를 주석으로 |
| 참고 | Standards(possible Middle Man) | catalog/templatetags/member.py:16-24 | 필터 둘이 pricing 함수에 그대로 넘긴다. 템플릿에서 쓰려면 필터 등록이 필요하므로 정당한 위임 | 그대로 둔다 |
| 참고 | Standards(가독성) | templates/partials/header_extra.html:11 | `{% load member %}`가 배너 줄 가운데에 있다. 출력 영향 없음 | 파일 첫 줄로 옮길 수 있다 |

반영 판단: 필수 수정이 없어 이번에는 고치지 않는다(지적은 가설 — 세 건 모두 코드에서 사실이지만 동작 영향 없음).
