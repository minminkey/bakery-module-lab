"""문제 3 픽업 예약 — 회귀 테스트(지킬 기능). 고치기 전후 모두 통과해야 한다.

기대값은 업무 규칙(docs/rules-3.md)으로 정한 결과다. 데이터는 notes/keep-3.md 「정답 데이터셋」 그대로다.
공통 조건: 본점 08:00~20:00 월요일 휴무, 상품 호두 깜빠뉴, 지금 = 2026-12-01(화) 14:00 서울 시각.
픽업 날짜는 화~토요일로 잡는다 — 월 · 일요일은 이번에 고칠 휴무 요일 판단(재현 C1)이 걸려 있다.
정답 칸의 None = 「예약 완료」(예약 1건 · 알림 1건 저장), 문구 = 그 안내로 거절(저장 0건).
"""

from django.test import TestCase

from catalog.tests.factories import make_category, make_product
from reservations.models import DailyCapacity, Reservation
from reservations.tests.flow import at, frozen_now, make_pickup_store, reserve, saved_counts

NOW = "2026-12-01 14:00"  # 화요일
SLUG = "walnut-campagne"
DONE = r"^예약 완료: 확인 번호 P\d{5}$"
MSG_TIME = "픽업 시각은 08:00~19:30 사이여야 합니다."
MSG_LEAD = "픽업은 지금부터 2시간 뒤부터 예약할 수 있습니다."
MSG_DAYS = "픽업은 오늘부터 7일 이내로만 예약할 수 있습니다."
MSG_QUANTITY = "한 번에 1~10개까지 예약할 수 있습니다."
MSG_OVER_2 = "선택한 날의 예약 가능 수량을 넘었습니다(남은 수량 2개)."


class PickupFeatureTests(TestCase):
    def setUp(self):
        self.store = make_pickup_store("본점", opens=8, closes=20, closed_weekday=0)  # 08:00~20:00, 월요일 휴무
        self.bread = make_category("빵", "bread", display_order=1)
        self.product = make_product("호두 깜빠뉴", self.bread, price=6500, slug=SLUG)

    # 기능: 픽업 예약 화면이 열린다 (OK) · F-COMMON-002 · T-COMMON-002-FUNC-001
    def test_ok_reservation_page_opens(self):
        # Given: 본점과 호두 깜빠뉴가 있다(setUp)
        # When: 예약 화면을 연다
        with frozen_now(NOW):
            response = self.client.get("/reservations/new/")
        html = response.content.decode("utf-8")
        # Then: 200, 매장 「본점」 · 상품 선택 칸 · 「예약 현황」 표가 보인다
        self.assertEqual(response.status_code, 200)
        self.assertIn("본점 (08:00~20:00, 월요일 휴무)", html)
        self.assertIn('id="product"', html)
        self.assertIn("빵 · 호두 깜빠뉴", html)
        self.assertIn("<h2>예약 현황</h2>", html)
        self.assertIn('id="reservation-status"', html)

    # 기능: 규칙을 모두 지킨 예약은 받고, 예약 1건과 매장 알림 1건을 저장한다 (OK) · F-PICKUP-001 · T-PICKUP-001-FUNC-001
    def test_ok_valid_reservation_saves_one_and_notifies(self):
        for pickup_date, pickup_time, quantity in [("2026-12-02", "11:00", 2)]:  # Given: 정답 데이터셋 한 줄 = subTest 한 행(수요일 11:00, 2개)
            with self.subTest(pickup=f"{pickup_date} {pickup_time}", quantity=quantity):
                before = saved_counts()
                # When: 예약 화면에 예약을 보낸다
                with frozen_now(NOW):
                    result = reserve(self.client, self.store, SLUG, quantity, pickup_date, pickup_time)
                after = saved_counts()
                # Then: 「예약 완료」가 보이고 예약 1건 · 알림 1건이 저장된다
                self.assertEqual(result["status"], 200)
                self.assertRegex(result["message"], DONE)
                self.assertEqual(after["reservations"] - before["reservations"], 1)
                self.assertEqual(after["notifications"] - before["notifications"], 1)

    # 기능: 픽업 시각은 영업시간 안, 마감 30분 전까지만 받는다 (RP2) · F-PICKUP-002 · T-PICKUP-002-FUNC-001
    def test_rp2_pickup_time_within_hours_until_30min_before_close(self):
        rows = [  # Given: 정답 데이터셋 한 줄 = subTest 한 행(수요일 12-02, 2개)
            ("19:30", None),      # 마감 30분 전 → 예약 완료
            ("19:31", MSG_TIME),  # 한 칸 넘음 → 안내
            ("08:00", None),      # 여는 시각 → 예약 완료
            ("07:59", MSG_TIME),  # 한 칸 넘음 → 같은 안내
        ]
        for pickup_time, expected in rows:
            with self.subTest(pickup_time=pickup_time):
                before = saved_counts()
                # When: 예약 화면에 예약을 보낸다
                with frozen_now(NOW):
                    result = reserve(self.client, self.store, SLUG, 2, "2026-12-02", pickup_time)
                after = saved_counts()
                saved = (after["reservations"] - before["reservations"], after["notifications"] - before["notifications"])
                # Then: 받으면 「예약 완료」 + 1건씩 저장, 거절이면 안내 문구 그대로 + 저장 0건
                if expected is None:
                    self.assertRegex(result["message"], DONE)
                    self.assertEqual(saved, (1, 1))
                else:
                    self.assertEqual(result["message"], expected)
                    self.assertEqual(saved, (0, 0))

    # 기능: 픽업은 지금부터 2시간 뒤부터 받는다 (RP3) · F-PICKUP-003 · T-PICKUP-003-FUNC-001
    def test_rp3_pickup_from_two_hours_later(self):
        rows = [  # Given: 정답 데이터셋 한 줄 = subTest 한 행(지금 12-01(화) 14:00, 오늘 픽업, 2개)
            ("16:00", None),      # 정확히 2시간 뒤 → 예약 완료
            ("15:59", MSG_LEAD),  # 한 칸 넘음 → 안내
        ]
        for pickup_time, expected in rows:
            with self.subTest(pickup_time=pickup_time):
                before = saved_counts()
                # When: 예약 화면에 예약을 보낸다
                with frozen_now(NOW):
                    result = reserve(self.client, self.store, SLUG, 2, "2026-12-01", pickup_time)
                after = saved_counts()
                saved = (after["reservations"] - before["reservations"], after["notifications"] - before["notifications"])
                # Then: 받으면 「예약 완료」 + 1건씩 저장, 거절이면 안내 문구 그대로 + 저장 0건
                if expected is None:
                    self.assertRegex(result["message"], DONE)
                    self.assertEqual(saved, (1, 1))
                else:
                    self.assertEqual(result["message"], expected)
                    self.assertEqual(saved, (0, 0))

    # 기능: 픽업 날짜는 오늘부터 7일 이내만 받는다 (RP4) · F-PICKUP-004 · T-PICKUP-004-FUNC-001
    def test_rp4_pickup_date_within_seven_days(self):
        rows = [  # Given: 정답 데이터셋 한 줄 = subTest 한 행(오늘 12-01(화), 11:00, 2개)
            ("2026-12-08", None),      # 7일째(화) → 예약 완료
            ("2026-12-09", MSG_DAYS),  # 8일째(수) → 안내
        ]
        for pickup_date, expected in rows:
            with self.subTest(pickup_date=pickup_date):
                before = saved_counts()
                # When: 예약 화면에 예약을 보낸다
                with frozen_now(NOW):
                    result = reserve(self.client, self.store, SLUG, 2, pickup_date, "11:00")
                after = saved_counts()
                saved = (after["reservations"] - before["reservations"], after["notifications"] - before["notifications"])
                # Then: 받으면 「예약 완료」 + 1건씩 저장, 거절이면 안내 문구 그대로 + 저장 0건
                if expected is None:
                    self.assertRegex(result["message"], DONE)
                    self.assertEqual(saved, (1, 1))
                else:
                    self.assertEqual(result["message"], expected)
                    self.assertEqual(saved, (0, 0))

    # 기능: 한 번에 1~10개만 받는다 (RP5) · F-PICKUP-005 · T-PICKUP-005-FUNC-001
    def test_rp5_quantity_one_to_ten(self):
        rows = [  # Given: 정답 데이터셋 한 줄 = subTest 한 행(수요일 12-02 11:00, 하루 한도 20개 안)
            (1, None),
            (10, None),
            (0, MSG_QUANTITY),
            (11, MSG_QUANTITY),
        ]
        for quantity, expected in rows:
            with self.subTest(quantity=quantity):
                before = saved_counts()
                # When: 예약 화면에 예약을 보낸다
                with frozen_now(NOW):
                    result = reserve(self.client, self.store, SLUG, quantity, "2026-12-02", "11:00")
                after = saved_counts()
                saved = (after["reservations"] - before["reservations"], after["notifications"] - before["notifications"])
                # Then: 받으면 「예약 완료」 + 1건씩 저장, 거절이면 안내 문구 그대로 + 저장 0건
                if expected is None:
                    self.assertRegex(result["message"], DONE)
                    self.assertEqual(saved, (1, 1))
                else:
                    self.assertEqual(result["message"], expected)
                    self.assertEqual(saved, (0, 0))

    # 기능: 같은 시각에 몰린 예약이 하루 한도를 넘으면 남은 수량을 안내하고 거절한다 (RP6) · F-PICKUP-006 · T-PICKUP-006-FUNC-001
    def test_rp6_same_time_over_daily_limit_shows_remaining(self):
        DailyCapacity.objects.create(store=self.store, product=self.product, daily_limit=12)  # Given: 하루 한도 12개
        rows = [  # Given: 정답 데이터셋 한 줄 = subTest 한 행 — 행마다 다른 날(수 · 목) 같은 시각 11:00에 10개가 먼저 있다
            ("2026-12-02", 2, None),        # 10 + 2 = 12 → 예약 완료(한도를 딱 채움)
            ("2026-12-03", 3, MSG_OVER_2),  # 10 + 3 > 12 → 「남은 수량 2개」 안내로 거절
        ]
        for pickup_date, quantity, expected in rows:
            with self.subTest(pickup_date=pickup_date, quantity=quantity):
                Reservation.objects.create(store=self.store, product=self.product, quantity=10,
                                           pickup_at=at(f"{pickup_date} 11:00"), created_at=at(NOW))
                before = saved_counts()
                # When: 같은 시각 11:00에 예약을 보낸다
                with frozen_now(NOW):
                    result = reserve(self.client, self.store, SLUG, quantity, pickup_date, "11:00")
                after = saved_counts()
                saved = (after["reservations"] - before["reservations"], after["notifications"] - before["notifications"])
                # Then: 받으면 「예약 완료」 + 1건씩 저장, 거절이면 남은 수량 안내 그대로 + 저장 0건
                if expected is None:
                    self.assertRegex(result["message"], DONE)
                    self.assertEqual(saved, (1, 1))
                else:
                    self.assertEqual(result["message"], expected)
                    self.assertEqual(saved, (0, 0))

    # 기능: 여러 규칙을 함께 어기면 우선순위가 가장 높은 안내 하나만 보인다 (PRIO) · F-PICKUP-007 · T-PICKUP-007-FUNC-001
    def test_prio_only_highest_priority_message(self):
        rows = [  # Given: 정답 데이터셋 한 줄 = subTest 한 행 — 수량 11개(RP5) + 8일째 12-09(RP4) + 07:59(RP2)
            (11, "2026-12-09", "07:59", MSG_QUANTITY),  # 수량 안내 하나만
        ]
        for quantity, pickup_date, pickup_time, expected in rows:
            with self.subTest(quantity=quantity, pickup=f"{pickup_date} {pickup_time}"):
                before = saved_counts()
                # When: 예약 화면에 예약을 보낸다
                with frozen_now(NOW):
                    result = reserve(self.client, self.store, SLUG, quantity, pickup_date, pickup_time)
                after = saved_counts()
                # Then: 결과 문구는 수량 안내 하나뿐이고(날짜 · 시각 안내는 보이지 않는다) 저장 0건
                self.assertEqual(result["message"], expected)
                self.assertNotIn(MSG_DAYS, result["message"])
                self.assertNotIn(MSG_TIME, result["message"])
                self.assertEqual(after, before)
