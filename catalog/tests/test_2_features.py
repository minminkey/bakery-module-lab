"""문제 2 회원가 — 회귀 테스트(지킬 기능). 고치기 전후 모두 통과해야 한다.

기대값은 업무 규칙(docs/rules-2.md)으로 계산한 값이다. 데이터는 notes/keep-2.md 「정답 데이터셋」 그대로다(한 줄 = subTest 한 행).
골드 등급의 장바구니 단가 · 줄 금액 · 합계는 지금 틀린 알려진 버그라 여기서 보지 않는다 — 재현 테스트 C1(test_2_problem.py)이 본다.
"""

from django.test import TestCase

from catalog.tests.factories import make_category, make_product
from catalog.tests.pricing_flow import _rows, _text, screen_prices, set_tier


class PricingFeatureTests(TestCase):
    def setUp(self):
        self.bread = make_category("식빵", "bread", display_order=1)

    # 기능: 일반 등급에는 모든 화면에서 정가가 보인다 (P1) · F-PRICING-001 · T-PRICING-001-FUNC-001
    def test_p1_basic_tier_sees_list_price_everywhere(self):
        # Given: 정답 데이터셋 한 줄 = subTest 한 행 (등급, 정가, 수량 → 화면마다 보일 글자)
        walnut = make_product("호두 깜빠뉴", self.bread, price=4350)
        cases = [
            ("일반 등급, 정가 4,350원", walnut, "basic", 1,
             {"list": "4,350원", "detail": "4,350원", "cart_unit": "4,350원", "order_unit": "4,350원"}),
            ("같은 상품을 골드 등급으로", walnut, "gold", 1,
             {"list": "3,910원", "detail": "3,910원", "order_unit": "3,910원"}),  # 4,350 × 90 ÷ 100 = 3,915 → 3,910원
            ("일반 등급, 정가 2,995원 3개", make_product("우유 식빵", self.bread, price=2995), "basic", 3,
             {"list": "2,995원", "detail": "2,995원", "cart_unit": "2,995원", "order_unit": "2,995원",
              "cart_line": "8,985원", "banner": ""}),  # 2,995 × 3 = 8,985원, 일반은 배너 없음
        ]
        for label, product, tier, quantity, expected in cases:
            with self.subTest(label):
                # When: 등급 선택 → 목록 → 상세 → 장바구니 → 주문 흐름을 따라 한다
                seen = screen_prices(self.client, product.slug, quantity=quantity, tier=tier)
                # Then: 화면마다 보이는 금액 · 문구가 규칙으로 계산한 값과 같다
                for key, value in expected.items():
                    self.assertEqual(seen[key], value, f"{label}: {key}")

    # 기능: 골드 회원가는 정가에서 할인율만큼 깎고 10원 미만을 버린 값이다 (P2) · F-PRICING-002 · T-PRICING-002-FUNC-001
    def test_p2_gold_price_floors_to_10won(self):
        # Given: 정답 데이터셋 한 줄 = subTest 한 행 (정가 → 골드 회원가)
        cases = [
            (4350, "3,910원"),  # 버릴 끝자리가 있다: 4,350 × 90 ÷ 100 = 3,915 → 3,910원
            (5000, "4,500원"),  # 버릴 끝자리가 없다: 5,000 × 90 ÷ 100 = 4,500원
        ]
        for price, expected in cases:
            with self.subTest(price=price):
                item = make_product(f"정가 {price}", self.bread, price=price)
                # When: 골드 등급으로 목록 · 상세 · 주문 화면을 연다
                seen = screen_prices(self.client, item.slug, quantity=1, tier="gold")
                # Then: 목록 · 상세 · 주문 단가가 모두 규칙대로 버린 회원가다
                for key in ("list", "detail", "order_unit"):
                    self.assertEqual(seen[key], expected, f"정가 {price}원: {key}")

    # 기능: 줄 금액은 단가 × 수량이고, 합계는 줄 금액을 더한 값이다 (P3) · F-PRICING-003 · T-PRICING-003-FUNC-001
    def test_p3_line_total_and_order_total(self):
        # Given: 정답 데이터셋 한 줄 = subTest 한 행 (골드 주문에 담을 [(정가, 수량)] → 줄 금액 · 주문 금액)
        walnut = make_product("호두 깜빠뉴", self.bread, price=4350)  # 골드 회원가 3,910원
        plain = make_product("버터 식빵", self.bread, price=5000)  # 골드 회원가 4,500원
        cases = [
            ("3,910원 2개", [(walnut, 2)], {walnut.slug: "7,820원"}, None),  # 3,910 × 2 = 7,820원
            ("3,910원 2개 + 4,500원 1개", [(walnut, 2), (plain, 1)],
             {walnut.slug: "7,820원", plain.slug: "4,500원"}, "12,320원"),  # 7,820 + 4,500 × 1 = 12,320원
        ]
        for label, items, line_totals, order_total in cases:
            with self.subTest(label):
                set_tier(self.client, "gold")
                self.client.post("/cart/clear/")
                for product, quantity in items:
                    self.client.post(f"/cart/add/{product.slug}/", {"quantity": quantity})
                # When: 주문하고 주문 완료 화면을 연다
                page = self.client.post("/order/", follow=True).content.decode("utf-8")
                # Then: 주문 완료 화면의 줄 금액과 주문 금액이 규칙으로 계산한 값이다
                lines = {row["slug"]: row["line_total"] for row in _rows(page, "data-line")}
                self.assertEqual(lines, line_totals, label)
                if order_total:
                    self.assertEqual(_text(page, "order-total"), order_total, label)

    # 기능: 헤더 배너의 할인율은 실제로 적용하는 할인율과 같다 (P4) · F-PRICING-004 · T-PRICING-004-FUNC-001
    def test_p4_banner_shows_applied_rate(self):
        # Given: 정답 데이터셋 한 줄 = subTest 한 행 (지금 설정 할인율 10%인 골드 등급 → 배너 문구)
        walnut = make_product("호두 깜빠뉴", self.bread, price=4350)
        cases = [("할인율 10%인 골드 등급", "골드 회원 10% 할인")]
        for label, expected in cases:
            with self.subTest(label):
                # When: 골드 등급으로 상세 화면과 머리글이 있는 다른 화면들을 연다
                seen = screen_prices(self.client, walnut.slug, quantity=1, tier="gold")
                banners = {"상세": seen["banner"]}
                for name, url in [("홈", "/"), ("상품 목록", "/products/"), ("장바구니", "/cart/"),
                                  ("픽업 예약", "/reservations/new/")]:
                    banners[name] = _text(self.client.get(url).content.decode("utf-8"), "member-banner")
                # Then: 모든 화면의 배너가 실제로 적용하는 할인율을 적는다
                for name, banner in banners.items():
                    self.assertEqual(banner, expected, f"{label}: {name} 화면 배너")
