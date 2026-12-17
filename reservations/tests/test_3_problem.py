"""문제 3 픽업 예약 — 재현 테스트. 고치기 전에는 실패가 정상, 고친 뒤 통과해야 한다.

기대값은 업무 규칙(docs/rules-3.md RP1 · RP6, 결정 테이블 E2 · E3 · E8 · E9)으로 정한 결과다. 지금 화면 결과를 옮겨 적지 않는다.
공통 조건: 본점 08:00~20:00 월요일 휴무, 상품 호두 깜빠뉴, 지금 = 2026-12-01(화) 14:00 서울 시각.
정답 칸의 None = 「예약 완료」(예약 1건 · 알림 1건 저장), 문구 = 그 안내로 거절(저장 0건).
"""

from django.test import TestCase

from catalog.tests.factories import make_category, make_product
from reservations.models import DailyCapacity, Reservation
from reservations.tests.flow import at, frozen_now, make_pickup_store, reserve, saved_counts

NOW = "2026-12-01 14:00"  # 화요일
SLUG = "walnut-campagne"
DONE = r"^예약 완료: 확인 번호 P\d{5}$"
MSG_CLOSED = "선택한 날(월요일)은 본점 휴무일입니다."
MSG_OVER_2 = "선택한 날의 예약 가능 수량을 넘었습니다(남은 수량 2개)."


class PickupProblemTests(TestCase):
    def setUp(self):
        self.store = make_pickup_store("본점", opens=8, closes=20, closed_weekday=0)  # 08:00~20:00, 월요일 휴무
        self.bread = make_category("빵", "bread", display_order=1)
        self.product = make_product("호두 깜빠뉴", self.bread, price=6500, slug=SLUG)

    # 기능: 휴무 요일에는 거절하고, 휴무가 아닌 요일에는 받는다 (C1) · F-PICKUP-008 · T-PICKUP-008-REG-001
    def test_c1_closed_weekday_rejected_other_days_accepted(self):
        rows = [  # Given: 정답 데이터셋 한 줄 = subTest 한 행(11:00, 2개)
            ("2026-12-07", MSG_CLOSED),  # 월요일(휴무) → 휴무 안내로 거절
            ("2026-12-06", None),        # 일요일(휴무 아님) → 예약 완료
        ]
        for pickup_date, expected in rows:
            with self.subTest(pickup_date=pickup_date):
                before = saved_counts()
                # When: 예약 화면에 예약을 보낸다
                with frozen_now(NOW):
                    result = reserve(self.client, self.store, SLUG, 2, pickup_date, "11:00")
                after = saved_counts()
                saved = (after["reservations"] - before["reservations"], after["notifications"] - before["notifications"])
                # Then: 받으면 「예약 완료」 + 1건씩 저장, 거절이면 휴무 안내 그대로 + 저장 0건
                if expected is None:
                    self.assertRegex(result["message"], DONE)
                    self.assertEqual(saved, (1, 1))
                else:
                    self.assertEqual(result["message"], expected)
                    self.assertEqual(saved, (0, 0))

    # 기능: 하루 한도는 시각이 달라도 그날 합계로 센다 (C2) · F-PICKUP-009 · T-PICKUP-009-REG-001
    def test_c2_daily_limit_counts_whole_day(self):
        DailyCapacity.objects.create(store=self.store, product=self.product, daily_limit=12)  # Given: 하루 한도 12개
        rows = [  # Given: 정답 데이터셋 한 줄 = subTest 한 행 — 행마다 다른 날(수 · 목) 11:00에 10개가 먼저 있고 12:00에 예약한다
            ("2026-12-02", 3, MSG_OVER_2),  # 10 + 3 > 12 → 「남은 수량 2개」 안내로 거절
            ("2026-12-03", 2, None),        # 10 + 2 = 12 → 예약 완료(한도를 딱 채움)
        ]
        for pickup_date, quantity, expected in rows:
            with self.subTest(pickup_date=pickup_date, quantity=quantity):
                Reservation.objects.create(store=self.store, product=self.product, quantity=10,
                                           pickup_at=at(f"{pickup_date} 11:00"), created_at=at(NOW))
                before = saved_counts()
                # When: 같은 날 다른 시각 12:00에 예약을 보낸다
                with frozen_now(NOW):
                    result = reserve(self.client, self.store, SLUG, quantity, pickup_date, "12:00")
                after = saved_counts()
                saved = (after["reservations"] - before["reservations"], after["notifications"] - before["notifications"])
                # Then: 받으면 「예약 완료」 + 1건씩 저장, 거절이면 남은 수량 안내 그대로 + 저장 0건
                if expected is None:
                    self.assertRegex(result["message"], DONE)
                    self.assertEqual(saved, (1, 1))
                else:
                    self.assertEqual(result["message"], expected)
                    self.assertEqual(saved, (0, 0))
