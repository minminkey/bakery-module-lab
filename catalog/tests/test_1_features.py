"""문제 1 상품 목록 — 회귀 테스트(지킬 기능). 고치기 전후 모두 통과해야 한다.

기대값은 업무 규칙(docs/rules-1.md)으로 계산한 값이다. 데이터는 notes/keep-1.md 「정답 데이터셋」 그대로다.
"""

import re

from django.test import TestCase

from catalog.models import Review, Stock
from catalog.tests.factories import make_category, make_product, make_store
from catalog.tests.pages import by_name, names, read_rows

RATING_HEAD = re.compile(r"<h2>리뷰\s*<span[^>]*>(.*?)</span>", re.S)


def list_rows(client, url="/products/"):
    return read_rows(client.get(url).content)


def detail_rating(client, slug):
    found = RATING_HEAD.search(client.get(f"/products/{slug}/").content.decode("utf-8"))
    return " ".join(found.group(1).split()) if found else None


class ProductListFeatureTests(TestCase):
    def setUp(self):
        self.cake = make_category("케이크", "cake", display_order=1)
        self.bread = make_category("식빵", "bread", display_order=2)
        self.main = make_store("본점")
        self.gangnam = make_store("강남점")
        self.closed = make_store("수원점", is_open=False)

    # 기능: 판매 중인 상품만 목록에 보인다
    def test_r1_only_active_products_listed(self):
        for i in range(5):
            make_product(f"판매 상품 {i}", self.cake)
        make_product("판매 중지 상품", self.cake, is_active=False)
        rows = list_rows(self.client)
        self.assertEqual(len(rows), 5, f"판매 중 5개 + 판매 중지 1개 → 5줄이어야 하는데 {len(rows)}줄")
        self.assertNotIn("판매 중지 상품", names(rows))

    # 기능: 종류 순서대로, 같은 종류 안에서는 상품명 가나다순으로 나열한다
    def test_r2_category_order_then_name(self):
        make_product("우유 식빵", self.bread)
        make_product("호두 롤", self.cake)
        make_product("녹차 롤", self.cake)
        rows = list_rows(self.client)
        self.assertEqual(names(rows), ["녹차 롤", "호두 롤", "우유 식빵"])
        self.assertEqual([row["category"] for row in rows], ["케이크", "케이크", "식빵"])

    # 기능: 주요 재료는 가나다순 3개까지 보이고, 더 있으면 「외 N개」로 줄인다
    def test_r3_ingredients_boundary_three_and_four(self):
        make_product("재료 셋", self.cake, ingredients=["설탕", "버터", "밀가루"])
        make_product("재료 넷", self.cake, ingredients=["호두", "설탕", "버터", "밀가루"])
        rows = by_name(list_rows(self.client))
        self.assertEqual(rows["재료 셋"]["ingredients"], "밀가루, 버터, 설탕", "재료 3개 → 「외」 없이 3개 모두")
        self.assertEqual(rows["재료 넷"]["ingredients"], "밀가루, 버터, 설탕 외 1개", "재료 4개 → 3개 + 「외 1개」")

    # 기능: 주요 재료는 가나다순 3개까지 보이고, 더 있으면 「외 N개」로 줄인다
    def test_r3_ingredients_sorted_regardless_of_insert_order(self):
        make_product("재료 다섯", self.cake, ingredients=["호두", "버터", "밀가루", "설탕", "달걀"])
        rows = by_name(list_rows(self.client))
        self.assertEqual(rows["재료 다섯"]["ingredients"], "달걀, 밀가루, 버터 외 2개")

    # 기능: 재고는 영업 중인 매장만 더하고, 0이면 「품절」로 보인다
    def test_r4_stock_sums_open_stores_only(self):
        # 리뷰를 여러 개 붙여, 재고와 리뷰를 한 쿼리로 JOIN해 합계가 곱해지는 실수도 잡는다
        make_product("호두 롤", self.cake, stocks=[(self.main, 3), (self.gangnam, 4), (self.closed, 10)],
                     reviews=[4, 4, 5, 4, (1, True)])
        make_product("휴업 매장만", self.cake, stocks=[(self.closed, 5)], reviews=[5, 5])
        rows = by_name(list_rows(self.client))
        self.assertEqual(rows["호두 롤"]["stock"], "7개", "영업 3 + 영업 4 + 휴업 10 → 「7개」")
        self.assertEqual(rows["휴업 매장만"]["stock"], "품절", "휴업 매장에만 재고 5개 → 「품절」")

    # 기능: 재고는 영업 중인 매장만 더하고, 0이면 「품절」로 보인다
    def test_r4_soldout_boundary_zero_and_one(self):
        make_product("재고 0", self.cake, stocks=[(self.main, 0)])
        make_product("재고 1", self.cake, stocks=[(self.main, 1)])
        rows = by_name(list_rows(self.client))
        self.assertEqual(rows["재고 0"]["stock"], "품절")
        self.assertEqual(rows["재고 1"]["stock"], "1개")

    # 기능: 별점은 숨김 리뷰를 뺀 평균과 리뷰 수로 보이고, 없으면 「리뷰 없음」이다
    def test_r5_rating_in_list(self):
        make_product("반올림", self.cake, reviews=[4, 4, 5, 4, (1, True)])
        make_product("리뷰 0개", self.cake)
        make_product("숨김만", self.cake, reviews=[(5, True)])
        make_product("리뷰 1개", self.cake, reviews=[5])
        rows = by_name(list_rows(self.client))
        self.assertEqual(rows["반올림"]["rating"], "4.3 (4)", "4·4·5·4 + 숨김 1 → 평균 4.25 → 반올림 「4.3 (4)」")
        self.assertEqual(rows["리뷰 0개"]["rating"], "리뷰 없음")
        self.assertEqual(rows["숨김만"]["rating"], "리뷰 없음", "숨김 리뷰만 있으면 「리뷰 없음」")
        self.assertEqual(rows["리뷰 1개"]["rating"], "5.0 (1)")

    # 기능: 별점은 숨김 리뷰를 뺀 평균과 리뷰 수로 보이고, 없으면 「리뷰 없음」이다
    def test_r5_rating_in_detail(self):
        rounded = make_product("반올림", self.cake, reviews=[4, 4, 5, 4, (1, True)])
        empty = make_product("리뷰 0개", self.cake)
        self.assertEqual(detail_rating(self.client, rounded.slug), "4.3 (4)", "상품 상세의 별점도 목록과 같다")
        self.assertEqual(detail_rating(self.client, empty.slug), "리뷰 없음")

    # 기능: 상품명을 누르면 그 상품의 상세 화면으로 간다
    def test_r6_name_links_to_detail(self):
        make_product("링크 상품", self.cake, slug="cake-001")
        row = by_name(list_rows(self.client))["링크 상품"]
        self.assertEqual(row["href"], "/products/cake-001/")
        self.assertEqual(self.client.get(row["href"]).status_code, 200)

    # 기능: 재고 · 리뷰를 바꾸면 다음 요청에 바로 보인다
    def test_r7_changes_show_on_next_request(self):
        product = make_product("호두 롤", self.cake, stocks=[(self.main, 3), (self.gangnam, 4)], reviews=[4])
        first = by_name(list_rows(self.client))["호두 롤"]
        self.assertEqual((first["stock"], first["rating"]), ("7개", "4.0 (1)"))

        Stock.objects.filter(product=product, store=self.main).update(quantity=8)
        Review.objects.create(product=product, rating=2)
        second = by_name(list_rows(self.client))["호두 롤"]
        self.assertEqual(second["stock"], "12개", "본점 3 → 8로 바꾼 뒤 다시 열기 → 「12개」(8 + 4)")
        self.assertEqual(second["rating"], "3.0 (2)", "2점 리뷰를 더한 뒤 다시 열기 → 「3.0 (2)」")
