"""문제 2 회원가 — 재현 테스트. 고치기 전에는 실패가 정상이고, 고친 뒤 통과해야 한다.

기대값은 업무 규칙(docs/rules-2.md)으로 계산한 값이다. 지금 화면 값(장바구니 3,920원 등)을 정답으로 옮겨 적지 않는다.
"""

from django.test import TestCase, override_settings

from catalog.tests.factories import make_category, make_product
from catalog.tests.pricing_flow import screen_prices
from harness.problems.p2_member_price import follow_report, source_report


class PricingProblemTests(TestCase):
    def setUp(self):
        self.bread = make_category("식빵", "bread", display_order=1)
        self.walnut = make_product("호두 깜빠뉴", self.bread, price=4350, slug="walnut-campagne")

    # 기능: 장바구니 단가도 상세 화면의 회원가와 같다 (C1) · F-PRICING-005 · T-PRICING-005-REG-001
    def test_c1_cart_unit_matches_detail_member_price(self):
        # Given: 골드 등급, 호두 깜빠뉴(정가 4,350원) 2개
        # 규칙: 4,350 × 90 ÷ 100 = 3,915 → 10원 미만 버림 → 3,910원, 3,910 × 2 = 7,820원
        # When: 상세 → 장바구니 → 주문 흐름을 따라 한다
        seen = screen_prices(self.client, self.walnut.slug, quantity=2, tier="gold")
        # Then: 장바구니 단가 = 상세 회원가, 장바구니 줄 금액 · 합계 = 주문 금액
        self.assertEqual(seen["detail"], "3,910원")
        self.assertEqual(seen["cart_unit"], "3,910원", "장바구니 단가가 상세 회원가와 다르다")
        self.assertEqual(seen["cart_line"], "7,820원")
        self.assertEqual(seen["cart_total"], "7,820원", "장바구니 합계가 주문 금액과 다르다")
        self.assertEqual(seen["order_total"], "7,820원")

    # 기능: 할인율 설정만 바꾸면 다섯 화면이 모두 따라간다 (G1) · F-PRICING-006 · T-PRICING-006-REG-001
    def test_g1_all_five_screens_follow_rate_setting(self):
        # Given: 테스트 안에서만 골드 할인율을 15%로 덮어쓴다(4,350 × 85 ÷ 100 = 3,697.5 → 3,690원, 「골드 회원 15% 할인」)
        with override_settings(MEMBER_DISCOUNT_RATES={"basic": 0, "gold": 15}):
            # When: 골드, 호두 깜빠뉴 2개로 다섯 곳을 연다
            report = follow_report(screen_prices(self.client, self.walnut.slug, quantity=2, tier="gold"))
        # Then: 목록 · 상세 · 장바구니 · 주문 · 헤더 배너 다섯 곳 모두 따른다(5/5)
        not_following = {name: value for name, (ok, value) in report.items() if not ok}
        self.assertEqual(not_following, {}, f"설정을 따르지 않는 화면: {not_following}")

    # 기능: 할인율은 설정 한 곳에서만 읽고, 화면 코드에 숫자를 적지 않는다 (G2) · F-PRICING-007 · T-PRICING-007-REG-001
    def test_g2_rate_read_once_and_no_hardcoded_numbers(self):
        # Given: 지금 앱 코드(catalog/의 .py, templates/의 .html)
        # When: 설정 참조와 하드코딩 위치를 읽는다
        found = source_report()
        # Then: 설정 참조 1곳, 하드코딩 0곳
        self.assertEqual(len(found["setting_reads"]), 1, f"설정 참조: {found['setting_reads']}")
        self.assertEqual(found["literals"], [], f"하드코딩: {found['literals']}")
