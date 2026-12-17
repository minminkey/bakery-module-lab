# 문제 1 원인 분석 — 상품 목록이 점점 느려진다

## 결론

목록 템플릿이 상품 한 줄마다 종류 · 재료 · 재고 · 별점(2번)을 따로 조회한다. 상품 1개에 쿼리 5번이라, 쿼리 수가 상품 수에 비례한다(N+1 문제).

## 코드 따라가기 (요청 주소 → 뷰 → 템플릿 → 모델)

| 순서 | 위치 | 하는 일 | 쿼리 |
|---|---|---|---|
| 1 | `catalog/urls.py:9` | `/products/` → `views.product_list` | — |
| 2 | `catalog/views.py:29` | 판매 중 상품을 종류 순서 · 이름순으로 고른다. `select_related` · `prefetch_related`가 없다 | 상품 목록 1번 |
| 3 | `catalog/views.py:33` | `?category=`가 있으면 종류를 하나 읽는다 | 종류 선택 시 1번 |
| 4 | `catalog/views.py:37` → `views.py:11` | 종류 필터(`category_nav`) | 1번 |
| 5 | `templates/catalog/product_list.html:20` | `product.category.name` — FK를 상품마다 읽는다 | **상품마다 1번** |
| 6 | `product_list.html:23` → `catalog/models.py:54` | `ingredient_names` — `self.ingredients.order_by("name")` | **상품마다 1번** |
| 7 | `product_list.html:24` → `models.py:62` | `stock_total` — 영업 매장 재고 합계 aggregate | **상품마다 1번** |
| 8 | `product_list.html:27` → `models.py:68` | `rating_summary` — `if` 조건과 출력에서 **두 번** 부른다. property라 결과가 저장되지 않는다 | **상품마다 2번** |

- `products|length`(`product_list.html:5`)가 쿼리셋을 한 번 평가하고, 반복문은 그 결과를 다시 쓴다(추가 쿼리 없음).
- 디버그 바(`bakery/diagnostics.py`)와 회원 등급(`catalog/context_processors.py`)은 세션 쿠키만 읽고 쿼리를 내지 않는다.

## 측정값과 맞춰 보기

| 목록 | 고정 쿼리 | 상품마다 | 계산 | 잰 값 |
|---|---|---|---|---|
| 케이크 20개 | 3 (상품 · 선택 종류 · 종류 필터) | 5 | 3 + 20 × 5 = 103 | 103 |
| 식빵·하드빵 120개 | 3 | 5 | 3 + 120 × 5 = 603 | 603 |
| 전체 600개 | 2 (선택 종류 없음) | 5 | 2 + 600 × 5 = 3,002 | 3,002 |

세 목록 모두 계산이 잰 값과 정확히 같다 → 원인으로 채택할 수 있다.

## 고칠 방법 두 가지

| | A. 뷰에서 한 번에 읽고, 모델 property가 그 값을 쓴다 (추천) | B. 템플릿이 property 대신 뷰가 붙인 값을 직접 쓴다 |
|---|---|---|
| 방법 | `product_list`에서 `select_related("category")`, 재료를 이름순 `Prefetch`, 재고 합계와 보이는 리뷰의 합계 · 개수를 **상관 서브쿼리**로 붙인다. property는 붙은 값이 있으면 그것을 쓰고, 없으면 지금처럼 조회한다 | 뷰는 A와 같이 붙이고, 템플릿에서 재료 3개 자르기 · 「외 N개」 · 반올림을 다시 구현한다 |
| 바꾸는 파일 | `catalog/views.py` · `catalog/models.py` (2개) | `catalog/views.py` · `templates/catalog/product_list.html` · 계산을 옮길 곳(필터 또는 모델) (3개) |
| 화면 값 | 계산 코드(3개 자르기 · ROUND_HALF_UP 반올림)를 그대로 써서 그대로 | 계산이 두 곳에 생겨 R3 · R5가 어긋날 위험 |
| 상세 화면 | 붙은 값이 없으면 지금처럼 조회 → 그대로 | 영향 없음 |

**추천: A.** 바꾸는 파일이 적고, R3 · R5 계산이 한 곳(모델)에 남는다.

### 주의 — JOIN으로 합치면 값이 부풀려진다

재고와 리뷰를 한 쿼리에서 `Sum`/`Count`로 JOIN하면 행이 서로 곱해진다(재고 3행 × 리뷰 5행). 그래서 재고와 리뷰 합계는 각각 **상관 서브쿼리(Subquery)**로 붙인다.

### 제약 사항

- 페이지를 나누지 않는다(제약 1) — 모든 상품을 한 화면에 그대로 둔다.
- 캐시하지 않는다(제약 2 · R7) — 서브쿼리는 요청마다 새로 계산하므로 바뀐 재고 · 리뷰가 다음 요청에 바로 보인다.

예상 쿼리 수(추천안): 상품 1 + 재료 prefetch 1 + 종류 필터 1 (+ 선택 종류 1) = 전체 3 · 종류 목록 4. 상품 수와 무관하다.

## 범위

| 구분 | 파일 | 근거 |
|---|---|---|
| 수정 파일 | `catalog/views.py` | `product_list`(views.py:27-40)에서 한 번에 읽어 온다 |
| 수정 파일 | `catalog/models.py` | `ingredient_names` · `stock_total` · `rating_summary`(models.py:51-72)가 붙은 값을 쓰게 한다 |
| 건드리지 않을 파일 | `templates/catalog/product_list.html` | property 이름을 그대로 쓰므로 바꿀 필요 없다 |
| 건드리지 않을 파일 | `catalog/shop_views.py` · `templates/catalog/product_detail.html` | 상세 화면은 이번 문제가 아니다. `rating_summary`를 함께 쓰므로 영향만 받는다 |
| 건드리지 않을 파일 | `catalog/templatetags/member.py` · `catalog/context_processors.py` · `reservations/` | 회원가(문제 2) · 픽업 예약(문제 3) |

## 함께 영향받는 화면

- 상품 상세 `/products/<slug>/` — `product_detail.html:21`이 `product.rating_summary`를 쓴다. 상세 뷰(`shop_views.py:15`)는 값을 붙이지 않으므로 property의 「없으면 조회」 길을 탄다.
- 그 밖에 `ingredient_names` · `stock_total` · `rating_summary`를 쓰는 곳은 없다(검색: 앱 코드 · 템플릿 전체).

## 영향을 받는 기능 (지킬 기능 후보)

| 바꿀 코드 | 영향을 받는 기능 | 근거 |
|---|---|---|
| `views.py:product_list` | 판매 중인 상품만 보인다 (R1) | views.py:29 |
| `views.py:product_list` | 「종류」 칸과 종류 순서 · 상품명 가나다순 (R2) | views.py:29 · product_list.html:20 |
| `views.py:product_list` | 상품명 링크 → 상세 화면 (R6) | product_list.html:19 |
| `Product.ingredient_names` | 「주요 재료」 칸 (R3) | product_list.html:23 |
| `Product.stock_total` | 「재고」 칸과 「품절」 (R4) | product_list.html:24-25 |
| `Product.rating_summary` | 「평균 별점」 칸과 「리뷰 없음」 (R5) | product_list.html:27 |
| `Product.rating_summary` | **상품 상세의 별점** (R5) | product_detail.html:21 |
| `stock_total` · `rating_summary` | 재고 · 리뷰를 바꾸면 다음 요청에 바로 보인다 (R7) | product_list.html:24 · 27 |

체크리스트(`notes/keep-1.md`)에는 지금 예시 한 줄(품절)만 있다. 위 기능 — 특히 화면만 봐서는 안 보이는 **상품 상세의 별점** — 을 ★로 더해야 한다.
