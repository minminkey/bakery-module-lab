# 문제 2 원인 분석 — 골드 회원 금액이 화면마다 다르다

- 입력: docs/request-2.md · docs/rules-2.md · notes/problems.md 「요청 2」 · harness/CONTRACT-2.md 「문제 기록」
- 측정: `measure.py 2 --label repro` → `harness/results/2/measure-repro.json` (골드 · 호두 깜빠뉴 4,350원 × 2)
- 이 메모는 코드를 고치지 않고 원인 · 범위만 정한다. 근거는 직접 연 코드(파일:줄)와 잰 숫자다.

## 1. 요청 주소에서 코드까지

| 화면 | 주소 → URL 설정 | 뷰 | 템플릿 | 회원가를 내는 코드 | 할인율을 어디서 읽나 |
|---|---|---|---|---|---|
| 목록 | `/products/` → catalog/urls.py:9 | catalog/views.py:product_list (문제 1 파일) | templates/catalog/product_list.html:2,22 | 필터 catalog/templatetags/member.py:14-18 | `settings.MEMBER_DISCOUNT_RATES` (member.py:16) |
| 상세 | `/products/<slug>/` → catalog/urls.py:10 | catalog/shop_views.py:product_detail (14-28) | templates/catalog/product_detail.html:8-9 | shop_views.py:17-19 | `settings.MEMBER_DISCOUNT_RATES` (shop_views.py:17) |
| 장바구니 | `/cart/` → catalog/urls.py:12 | catalog/shop_views.py:cart_view (59-75) | templates/catalog/cart.html:13,15,20 | shop_views.py:68-73 | 읽지 않음 — `0.9` 하드코딩 (shop_views.py:70) |
| 주문 | `POST /order/` → catalog/urls.py:15 · `/order/<번호>/` → :16 | order_create (78-101) → order_complete (104-106) | templates/catalog/order_complete.html:12,14,19 | shop_views.py:91-97 → OrderLine.unit_price에 저장(catalog/models.py:121) | 읽지 않음 — `0.9` 하드코딩 (shop_views.py:92) |
| 헤더 배너 | 모든 화면: base.html:57 → `{% include "partials/header_extra.html" %}` | 등급만 catalog/context_processors.py:7,9 (member_tier) | templates/partials/header_extra.html:11 | — | 읽지 않음 — 문구 「골드 회원 10% 할인」 하드코딩 |

- 설정: bakery/settings.py:69 `MEMBER_DISCOUNT_RATES = {"basic": 0, "gold": 10}`
- base.html을 쓰는 화면(extends): catalog/cart.html · home.html · order_complete.html · product_detail.html · product_list.html · reservations/done.html · reservations/new.html. 그래서 배너 줄은 픽업 예약 화면에서도 실행된다.

## 2. 원인 후보를 잰 숫자로 거르기

호두 깜빠뉴 4,350원, 골드 10%, 2개. 모든 값을 코드에 적힌 식 그대로 계산했다(python으로 직접 확인).

| 화면 | 코드의 식 | 계산 | 잰 값 | 맞나 |
|---|---|---|---|---|
| 목록 | `price*(100-rate)//100`, `d - d%10` | 3,915 → 3,910 | 3,910원 | O |
| 상세 | 같은 식 (shop_views.py:18-19) | 3,915 → 3,910 | 3,910원 | O |
| 장바구니 단가 | `int(Decimal(price*0.9).quantize(Decimal("1E1"), ROUND_HALF_UP))` (shop_views.py:70) | 4350*0.9 = 3915.0 → 10원 단위 **반올림** → 3,920 | 3,920원 | O |
| 장바구니 줄 · 합계 | `unit_price*quantity`, `sum` (shop_views.py:73-74) | 3,920 × 2 = 7,840 | 7,840원 / 7,840원 | O |
| 주문 단가 · 금액 | `int(price*0.9)//10*10` (shop_views.py:92), `×quantity`, 합 | 3,915 → 3,910, × 2 = 7,820 | 3,910원 / 7,820원 | O |
| 배너 | 고정 문구 | 「골드 회원 10% 할인」 | 같음 | O |
| 15%로 덮어썼을 때 | 목록 · 상세만 설정을 읽음 | 목록 · 상세 3,690 · 장바구니 3,920 · 주문 3,910 · 배너 10% | 같음(설정 반영 2/5) | O |

- 채택한 원인: 화면마다 회원가 계산이 따로 있다. ① 장바구니만 「10원 미만 버림」 대신 「10원 단위 반올림」을 쓴다(shop_views.py:70). 그래서 일의 자리가 5 이상인 값(3,915)에서 상세와 10원 차이가 난다. ② 장바구니 · 주문의 `0.9`(shop_views.py:70 · :92)와 배너 문구(header_extra.html:11)가 설정을 읽지 않는다. 그래서 할인율을 바꾸면 이 세 곳이 따라가지 않는다.
- 버린 후보: 「주문이 틀렸다」 — 주문 단가 3,910원 · 금액 7,820원은 규칙 P2 · P3로 계산한 값과 같다. 고객이 본 「결제 금액이 다르다」는 장바구니 쪽 반올림 때문이다.
- 참고: 주문 식은 지금 숫자로는 맞지만 float 곱셈(`int(price*0.9)`)이다. 고칠 때는 정수 식으로 합치는 편이 안전하다.

## 3. 지금 코드로 할인율을 15%로 바꾸려면 몇 곳을 고쳐야 하나

4곳이다. 측정의 `"15%로 바꿀 곳": 4` = 설정 1곳 + 따라가지 않는 화면 3곳.

1. bakery/settings.py:69 — 설정값(운영팀 몫)
2. catalog/shop_views.py:70 — 장바구니의 `0.9`
3. catalog/shop_views.py:92 — 주문의 `0.9`
4. templates/partials/header_extra.html:11 — 배너 문구의 `10%`

고친 뒤 목표는 설정 1곳뿐이다.

## 4. 고칠 방법 두 가지 견주기

| | 방법 A (추천): 공용 계산 모듈 하나 | 방법 B: 장바구니 · 주문 식만 상세 식으로 복사 |
|---|---|---|
| 하는 일 | 새 `catalog/pricing.py`에 「등급 → 할인율」(설정 참조는 여기 한 곳)과 「정가, 등급 → 회원가(정수, 10원 미만 버림)」를 둔다. 상세 · 장바구니 · 주문 뷰와 목록 필터가 이 함수를 부른다. 배너는 member.py에 할인율 필터를 더해 header_extra.html이 출력한다 | 장바구니 · 주문에서 `settings.MEMBER_DISCOUNT_RATES`를 읽고 상세와 같은 버림 식을 복사한다. 배너는 context_processors.py가 설정을 읽어 넘긴다 |
| 바꾸는 파일 | catalog/pricing.py(새) · catalog/shop_views.py · catalog/templatetags/member.py · templates/partials/header_extra.html (4개) | catalog/shop_views.py · catalog/context_processors.py · templates/partials/header_extra.html (3개) |
| 화면 값 | 목록 · 상세 · 주문은 그대로 3,910원, 장바구니 3,920 → 3,910원(규칙대로) | 같음 |
| 다른 화면 | 배너 줄은 모든 화면(픽업 예약 포함)에서 실행된다. 목록 필터는 문제 1의 목록 화면에서 쓴다 | 배너와 공용 컨텍스트 프로세서가 모든 화면에서 실행된다 |
| 제약 1 (설정 한 곳) | O — 설정 참조 1곳(G2) | X — 설정 참조 4~5곳. G2 실패 |
| 제약 2 (뷰 · 템플릿에 숫자 · 버림 규칙 금지) | O — 버림 규칙은 pricing.py에만 있다 | X — 뷰 세 곳에 버림 식이 남는다 |
| 제약 3 · 4 | O — 설정값 · 표시 형식 그대로 | O |

추천: 방법 A. 방법 B는 파일이 하나 적지만 제약 1 · 2와 G2를 어긴다.

함정(고칠 때 주의할 점):
- 반올림 대신 버림: `round`, `ROUND_HALF_UP`, `Decimal.quantize`를 쓰면 3,915가 3,920이 된다. `d - d % 10` 또는 `d // 10 * 10`(정수)을 쓴다.
- float를 쓰지 않는다: `price * (100 - rate) // 100` 정수 식을 쓴다. 15%의 정답은 4,350 × 85 // 100 = 3,697 → 3,690원이다.
- 일반 등급: 할인이 없으면 정가를 그대로 돌려준다(끝자리 버림을 적용하면 P1을 어긴다).
- 배너 문구 형식(「골드 회원 10% 할인」)과 id(`member-banner`)는 그대로 둔다(제약 4, pricing_flow.py가 id로 읽는다).
- 주문 완료 화면은 주문 때 저장한 단가(OrderLine.unit_price)를 보인다. 이미 저장된 주문 값은 바뀌지 않는다.
- 고친 뒤 `catalog/` · `templates/`의 코드에 `0.9`나 `10%` 글자를 남기지 않는다(G2 검사 `p2_member_price.py:42`).

## 5. 범위

- 수정 파일: catalog/pricing.py · catalog/shop_views.py · catalog/templatetags/member.py · templates/partials/header_extra.html
- 건드리지 않을 파일: bakery/settings.py(제약 3) · catalog/context_processors.py · catalog/views.py · catalog/models.py(문제 1) · templates/catalog/*.html(제약 4) · catalog/templatetags/bakery_format.py · reservations/(문제 3) · seed · bakery/diagnostics.py · 테스트 · 제공 도구 · harness/*.py
- 함께 영향받는 화면: header_extra.html은 base.html:57의 include로 모든 화면(홈 · 목록 · 상세 · 장바구니 · 주문 완료 · 픽업 예약 · 예약 완료)에서 실행된다. member.py 필터는 상품 목록(product_list.html:22)에서 쓴다.

| 바꿀 코드 | 영향을 받는 기능 | 근거(쓰는 곳) |
|---|---|---|
| catalog/pricing.py (새) | 다섯 곳의 회원가 · 할인율이 설정 하나를 따른다 (G1 · G2) | 아래 모든 행이 부른다 |
| shop_views.py:product_detail | 상세 회원가 (P1 · P2 · C1) | urls.py:10 · shop_views.py:17-19,22 · product_detail.html:8-9 |
| shop_views.py:cart_view | 장바구니 단가 · 줄 금액 · 합계 (P1 · P2 · P3 · C1 · G1) | urls.py:12 · shop_views.py:68-74 · cart.html:13,15,20 |
| shop_views.py:order_create | 주문 완료 단가 · 금액 (P1 · P2 · P3 · C1 · G1) | urls.py:15 · shop_views.py:91-97 · models.py:121 · order_complete.html:12,14,19 |
| member.py:member_price | 목록 골드 회원가 칸 (P1 · P2 · G1) | product_list.html:2,22 |
| header_extra.html 배너 · member.py 할인율 필터 | 모든 화면의 배너 할인율 (P4 · G1 · G2) | header_extra.html:11 ← base.html:57 ← 템플릿 7개 extends |

- 체크리스트(notes/keep-2.md)에 없던 영향 기능: P2 · P3 · P4 → 3단계 체크리스트에 더한다. P1 줄의 골드 행(→ 3,910원)은 일반 등급과 비교하는 대조 행으로 둔다.
- 문제 1 기능과 겹침: shop_views.py:product_detail은 상품 상세의 별점(F-CATALOG-005) · 상품명 링크 도착(F-CATALOG-006)도 실행한다 → 이 파일을 바꾸면 그 테스트도 선별에 들어간다(매핑).
