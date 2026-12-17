"""회원가 계산 — 할인율 설정을 읽는 곳과 회원가를 계산하는 규칙을 한 곳에 둔다(업무 규칙 P2 · 제약 1 · 2).

목록 · 상세 · 장바구니 · 주문 · 헤더 배너가 모두 이 모듈을 쓴다. 할인율은 설정 `MEMBER_DISCOUNT_RATES`에서만 읽는다.
"""

from django.conf import settings

PRICE_UNIT = 10  # 회원가는 이 단위 미만을 버린다


def discount_rate(tier):
    """회원 등급의 할인율(%)."""
    return settings.MEMBER_DISCOUNT_RATES.get(tier, 0)


def member_price(price, tier):
    """정가와 회원 등급으로 회원가(원)를 계산한다: 정가 × (100 − 할인율) ÷ 100, 단위 미만 버림.

    할인이 없는 등급은 정가를 그대로 돌려준다. 정수로만 계산한다(소수 곱셈의 오차로 버림 결과가 바뀌지 않게).
    """
    rate = discount_rate(tier)
    if not rate:
        return price
    discounted = price * (100 - rate) // 100
    return discounted - discounted % PRICE_UNIT
