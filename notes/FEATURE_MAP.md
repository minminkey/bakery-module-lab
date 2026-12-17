# 기능–코드–테스트 매핑

파일을 고쳤을 때 그 영향 범위의 테스트만 골라 돌리기 위한 표다. 한 행 = 기능 하나다.
읽는 법: 바뀐 파일을 「코드」 칸에서 찾는다 → 그 행의 「테스트」 칸의 테스트를 먼저 돌린다(선별 규칙은 CLAUDE.md 「공통 규칙」).

- ID 규칙은 CLAUDE.md 「이름 규칙」 › 「기능 · 테스트 ID」를 따른다. 지운 ID는 다시 쓰지 않는다.
- 「테스트」 칸은 `테스트 ID → 테스트 함수 이름`을 `<br>`로 나눠 적는다. 아직 테스트를 만들기 전인 기능은 비워 둔다(ID 검사가 건너뛴다).
- 두 담당이 함께 쓰는 파일이다. 담당은 직접 쓰지 않고, 보고를 받아 메인 대화가 한 번에 적는다.

## 공용 코드 — 모든 화면이 실행한다

아래 파일이 바뀌면 선별하지 않고 전체 테스트를 돌린다.

| 공용 파일 | 이유 |
|---|---|
| `templates/base.html` | 모든 화면의 뼈대 |
| `templates/partials/header_extra.html` | 모든 화면의 머리글(회원 등급 선택 · 골드 배너) — 공용 |
| `templates/partials/nav_extra.html` | 모든 화면의 메뉴(장바구니 · 픽업 예약 링크) — 공용 |
| `catalog/context_processors.py:member` | 모든 화면에 회원 등급 · 장바구니 수를 넘긴다 — 공용 |
| `bakery/settings.py` · `bakery/urls.py` | 설정 · 주소 전체 — 공용 |

## 매핑

| 기능 ID | 기능 | 코드(파일:함수) | 테스트(ID → 이름) | 검증 기준 번호 |
|---|---|---|---|---|
| F-CATALOG-001 | 판매 중인 상품만 목록에 보인다 | catalog/views.py:product_list · templates/catalog/product_list.html | T-CATALOG-001-FUNC-001 → test_r1_only_active_products_listed | 1:R1 |
| F-CATALOG-002 | 종류 순서대로, 같은 종류 안에서는 상품명 가나다순으로 나열한다 | catalog/views.py:product_list · templates/catalog/product_list.html | T-CATALOG-002-FUNC-001 → test_r2_category_order_then_name | 1:R2 |
| F-CATALOG-003 | 주요 재료는 가나다순 3개까지 보이고, 더 있으면 「외 N개」로 줄인다 | catalog/views.py:product_list · catalog/models.py:Product.ingredient_names · templates/catalog/product_list.html | T-CATALOG-003-FUNC-001 → test_r3_ingredients_boundary_three_and_four<br>T-CATALOG-003-FUNC-002 → test_r3_ingredients_sorted_regardless_of_insert_order | 1:R3 |
| F-CATALOG-004 | 재고는 영업 중인 매장만 더하고, 0이면 「품절」로 보인다 | catalog/views.py:product_list · catalog/models.py:Product.stock_total · templates/catalog/product_list.html | T-CATALOG-004-FUNC-001 → test_r4_stock_sums_open_stores_only<br>T-CATALOG-004-FUNC-002 → test_r4_soldout_boundary_zero_and_one | 1:R4 |
| F-CATALOG-005 | 별점은 숨김 리뷰를 뺀 평균과 리뷰 수로 보이고, 없으면 「리뷰 없음」이다(목록 · 상세) | catalog/views.py:product_list · catalog/models.py:Product.rating_summary · catalog/shop_views.py:product_detail · templates/catalog/product_list.html · templates/catalog/product_detail.html | T-CATALOG-005-FUNC-001 → test_r5_rating_in_list<br>T-CATALOG-005-FUNC-002 → test_r5_rating_in_detail | 1:R5 |
| F-CATALOG-006 | 상품명을 누르면 그 상품의 상세 화면으로 간다 | templates/catalog/product_list.html · catalog/shop_views.py:product_detail | T-CATALOG-006-FUNC-001 → test_r6_name_links_to_detail | 1:R6 |
| F-CATALOG-007 | 재고 · 리뷰를 바꾸면 다음 요청에 바로 보인다 | catalog/views.py:product_list · catalog/models.py:Product.stock_total · catalog/models.py:Product.rating_summary | T-CATALOG-007-FUNC-001 → test_r7_changes_show_on_next_request | 1:R7 |
| F-CATALOG-008 | 목록을 여는 쿼리 수가 상품 수와 무관하다 | catalog/views.py:product_list · catalog/models.py:Product | T-CATALOG-008-PERF-001 → test_g1_query_count_independent_of_product_count | 1:G1 |
| F-COMMON-001 | 홈 · 상품 목록 · 종류별 목록 · 상품 상세 화면이 열린다 | catalog/views.py:home · catalog/views.py:product_list · catalog/shop_views.py:product_detail | T-COMMON-001-FUNC-001 → test_pages_open | - |
| F-PRICING-001 | 일반 등급에는 모든 화면에서 정가가 보인다 | catalog/pricing.py:member_price · catalog/shop_views.py:product_detail · catalog/shop_views.py:cart_view · catalog/shop_views.py:order_create · catalog/templatetags/member.py:member_price | T-PRICING-001-FUNC-001 → test_p1_basic_tier_sees_list_price_everywhere | 2:P1 |
| F-PRICING-002 | 골드 회원가는 정가에서 할인율만큼 깎고 10원 미만을 버린 값이다 | catalog/pricing.py:member_price · catalog/shop_views.py:product_detail · catalog/shop_views.py:cart_view · catalog/shop_views.py:order_create · catalog/templatetags/member.py:member_price | T-PRICING-002-FUNC-001 → test_p2_gold_price_floors_to_10won | 2:P2 |
| F-PRICING-003 | 줄 금액은 단가 × 수량이고, 합계는 줄 금액을 더한 값이다 | catalog/pricing.py:member_price · catalog/shop_views.py:cart_view · catalog/shop_views.py:order_create · catalog/shop_views.py:order_complete | T-PRICING-003-FUNC-001 → test_p3_line_total_and_order_total | 2:P3 |
| F-PRICING-004 | 헤더 배너의 할인율은 실제로 적용하는 할인율과 같다 | templates/partials/header_extra.html(공용) · catalog/templatetags/member.py:discount_rate · catalog/pricing.py:discount_rate · catalog/context_processors.py:member(공용) | T-PRICING-004-FUNC-001 → test_p4_banner_shows_applied_rate | 2:P4 |
| F-PRICING-005 | 장바구니 단가도 상세 화면의 회원가와 같다 | catalog/pricing.py:member_price · catalog/shop_views.py:product_detail · catalog/shop_views.py:cart_view · catalog/shop_views.py:order_create | T-PRICING-005-REG-001 → test_c1_cart_unit_matches_detail_member_price | 2:C1 |
| F-PRICING-006 | 할인율 설정만 바꾸면 다섯 화면이 모두 따라간다 | catalog/pricing.py:member_price · catalog/pricing.py:discount_rate · catalog/shop_views.py:product_detail · catalog/shop_views.py:cart_view · catalog/shop_views.py:order_create · catalog/templatetags/member.py:member_price · templates/partials/header_extra.html(공용) | T-PRICING-006-REG-001 → test_g1_all_five_screens_follow_rate_setting | 2:G1 |
| F-PRICING-007 | 할인율은 설정 한 곳에서만 읽고, 화면 코드에 숫자를 적지 않는다 | catalog/pricing.py:discount_rate · catalog/pricing.py:member_price · catalog/shop_views.py · catalog/templatetags/member.py · templates/partials/header_extra.html(공용) | T-PRICING-007-REG-001 → test_g2_rate_read_once_and_no_hardcoded_numbers | 2:G2 |
| F-PICKUP-001 | 규칙을 모두 지킨 예약은 받고, 예약 1건과 매장 알림 1건을 저장한다 | reservations/views.py:reservation_new · reservations/models.py:Reservation.confirmation_code · templates/reservations/done.html | T-PICKUP-001-FUNC-001 → test_ok_valid_reservation_saves_one_and_notifies | 3:OK |
| F-PICKUP-002 | 픽업 시각은 영업시간 안, 마감 30분 전까지만 받는다 | reservations/views.py:reservation_new · templates/reservations/new.html | T-PICKUP-002-FUNC-001 → test_rp2_pickup_time_within_hours_until_30min_before_close | 3:RP2 |
| F-PICKUP-003 | 픽업은 지금부터 2시간 뒤부터 받는다 | reservations/views.py:reservation_new · templates/reservations/new.html | T-PICKUP-003-FUNC-001 → test_rp3_pickup_from_two_hours_later | 3:RP3 |
| F-PICKUP-004 | 픽업 날짜는 오늘부터 7일 이내만 받는다 | reservations/views.py:reservation_new · templates/reservations/new.html | T-PICKUP-004-FUNC-001 → test_rp4_pickup_date_within_seven_days | 3:RP4 |
| F-PICKUP-005 | 한 번에 1~10개만 받는다 | reservations/views.py:reservation_new · templates/reservations/new.html | T-PICKUP-005-FUNC-001 → test_rp5_quantity_one_to_ten | 3:RP5 |
| F-PICKUP-006 | 같은 시각에 몰린 예약이 하루 한도를 넘으면 남은 수량을 안내하고 거절한다 | reservations/views.py:reservation_new · templates/reservations/new.html | T-PICKUP-006-FUNC-001 → test_rp6_same_time_over_daily_limit_shows_remaining | 3:RP6 |
| F-PICKUP-007 | 여러 규칙을 함께 어기면 우선순위가 가장 높은 안내 하나만 보인다 | reservations/views.py:reservation_new · templates/reservations/new.html | T-PICKUP-007-FUNC-001 → test_prio_only_highest_priority_message | 3:PRIO |
| F-PICKUP-008 | 휴무 요일에는 거절하고, 휴무가 아닌 요일에는 받는다 | reservations/views.py:reservation_new · templates/reservations/new.html · templates/reservations/done.html | T-PICKUP-008-REG-001 → test_c1_closed_weekday_rejected_other_days_accepted | 3:C1 |
| F-PICKUP-009 | 하루 한도는 시각이 달라도 그날 합계로 센다 | reservations/views.py:reservation_new · templates/reservations/new.html · templates/reservations/done.html | T-PICKUP-009-REG-001 → test_c2_daily_limit_counts_whole_day | 3:C2 |
| F-COMMON-002 | 픽업 예약 화면이 열린다 | reservations/views.py:reservation_new · reservations/status.py:daily_status · templates/reservations/new.html · templates/reservations/_status.html | T-COMMON-002-FUNC-001 → test_ok_reservation_page_opens | - |
