# 문제 3 원인 분석 — 받으면 안 되는 픽업 예약이 들어온다

근거: docs/request-3.md · docs/rules-3.md · notes/problems.md 「요청 3」 · harness/CONTRACT-3.md 「문제 기록」 · harness/results/3/measure-repro.json(측정은 다시 돌리지 않음) · 직접 연 코드

## 1. 요청 주소에서 코드까지

| 단계 | 읽은 곳 | 하는 일 · 조회 |
|---|---|---|
| 주소 | bakery/urls.py:5 `reservations/` → reservations/urls.py:8 `new/` | `/reservations/new/` → `views.reservation_new` (다른 주소 없음) |
| 뷰(GET) | reservations/views.py:20-27 | 영업 중 매장(+pickup_setting) · 판매 중 상품 조회, 내일 11:00 기본값, `daily_status()`로 예약 현황 표 |
| 뷰(POST 입력) | reservations/views.py:30-39 | 매장 · 상품 · 수량 · 날짜 · 시각 해석, 실패면 400 + 안내 |
| 뷰(규칙 판단) | reservations/views.py:47-70 | elif 사슬 = 안내 우선순위: RP5(47) → RP4(49) → RP1(51) → RP2(58) → RP3(60) → RP6(63-70) |
| 뷰(저장) | reservations/views.py:78-84 | Reservation 1건 + Notification 1건 저장, done.html |
| 템플릿 | templates/reservations/new.html(5 안내, 23 현황 표) · done.html · _status.html · base.html(55 nav_extra, 57 header_extra) | 화면 글자 |
| 모델 | reservations/models.py:8-49 | PickupSetting.closed_weekday(0 = 월 … 6 = 일, 14줄) · DailyCapacity · Reservation.pickup_at(UTC 저장) |
| 표 | reservations/status.py:21-33 | 예약을 **서울 날짜**(`timezone.localtime(...).date()`)로 묶어 합계 · 한도 · 「한도 초과」 표시 — 판단하지 않음 |

## 2. 원인 후보와 잰 숫자 대조

### 원인 1 — 휴무 요일 비교가 하루 어긋난다 (C1) · reservations/views.py:51

`int(pickup_date.strftime("%w"))`는 0 = 일요일 … 6 = 토요일인데, `setting.closed_weekday`는 0 = 월요일 … 6 = 일요일(models.py:14, 매장 안내 label models.py:18, seed, flow.py:5 모두 같은 기준)이다. 그래서 휴무 요일 k이면 그 전날이 막힌다.

| 경우 | %w | closed_weekday | 코드 결과 | 잰 결과 |
|---|---|---|---|---|
| 12-07(월) 11:00, 2개 | 1 | 0 | 통과 → 이후 규칙 모두 통과 → 「예약 완료: 확인 번호 P00001」 | 같음 |
| 12-06(일) 11:00, 2개 | 0 | 0 | 걸림 → `WEEKDAYS[0]` = 「월」 → 「선택한 날(월요일)은 본점 휴무일입니다.」 | 같음 |

### 원인 2 — 하루 한도를 "같은 시각" 합계로 센다 (C2) · reservations/views.py:66

`Reservation.objects.filter(store=…, product=…, pickup_at=pickup_at)`는 픽업 **일시가 똑같은** 예약만 더한다. 규칙 RP6은 같은 날 합계다.

| 경우 | already(코드) | already + 수량 vs 한도 12 | 코드 결과 | 잰 결과 | 규칙 |
|---|---|---|---|---|---|
| 12-02 11:00에 10개, 12:00에 3개 | 0 | 3 ≤ 12 | 예약 완료 P00002 | 같음 | 거절(남은 2개) — 틀림 |
| 12-02 11:00에 10개, 12:00에 2개 | 0 | 2 ≤ 12 | 예약 완료 | 같음 | 완료 — 우연히 맞음 |
| 12-03 11:00에 10개, 12-02 12:00에 10개 | 0 | 10 ≤ 12 | 예약 완료 | 같음 | 완료 — 맞음 |

→ 계산값이 잰 5경우 모두와 같다(규칙과 다른 3 · 같은 2). 두 원인을 채택한다.

### 한 원인인가

아니다. 51줄은 요일만, 66줄은 일시가 같은지만 본다. 공통 코드가 없고, 한쪽을 고쳐도 다른 쪽 증상은 남는다. 같은 함수(reservation_new)의 다른 두 줄이라 수정 파일은 하나다.

## 3. 고칠 방법 견주기

### 휴무 요일

| 방법 | 바꾸는 파일 | 화면 값 | 다른 화면 | 제약 | 함정 |
|---|---|---|---|---|---|
| A. `pickup_date.weekday()`로 비교 (추천) | reservations/views.py | 휴무 안내 문구 · 요일 이름 그대로(WEEKDAYS 0 = 월) | 없음 | 1 · 2 · 3 지킴 | 없음(서울 날짜 `pickup_date` 그대로) |
| B. 저장 기준을 0 = 일요일로 바꿈 | models · seeding · status · flow.py · 데이터 이전 | 안내 label · 현황 표 요일까지 바뀜 | 예약 현황 표 | seed · 테스트 도구 수정 금지 위반 | 기존 데이터 어긋남 |

### 하루 한도

| 방법 | 바꾸는 파일 | 화면 값 | 다른 화면 | 제약 | 함정 |
|---|---|---|---|---|---|
| A. 같은 매장 · 상품 · 서울 날짜 구간 [그날 00:00, 다음 날 00:00) 합계 — `timezone.make_aware`(42줄과 같은 방식) 또는 `pickup_at__date=pickup_date`(USE_TZ · Asia/Seoul) (추천) | reservations/views.py | 「남은 수량 N개」 = 한도 − 그날 합계, 문구 그대로 | 없음 | 지킴 | UTC 날짜로 묶으면 서울 08:00(UTC 전날 23:00)이 전날로 들어간다 |
| B. status.py처럼 파이썬에서 전 예약을 돌며 서울 날짜로 더하기 / `daily_status()` 재사용 | views.py(+status.py 의존) | 같음 | status.py를 판단에 쓰면 표 코드가 판단 코드가 됨(status.py:3 "판단하지 않는다") | 지킴 | 예약 수만큼 읽음, 표 변경이 판단을 바꾸는 결합 |

추천: 두 줄 모두 A로 고친다. 파일 1개, 화면 문구 · 숫자 · 판단 순서(제약 1 · 3)와 저장 · 알림(제약 2)은 그대로다.

## 4. 범위

- 쓰는 곳 검색: `reservation_new` → reservations/urls.py:8만 씀. `closed_weekday` → models.py:14 · 18, seeding.py:34 · 43, flow.py:5 · 40-42, views.py:51-52. `pickup_at` 한도 조회 → views.py:66만.
- 수정 파일: reservations/views.py
- 건드리지 않을 파일: reservations/models.py · status.py · seeding.py · tests/flow.py · templates/reservations/* · templates/base.html · templates/partials/* · bakery/settings.py(RESERVATION_*) · catalog/ 전체 · bakery/diagnostics.py · harness/*.py
- 함께 영향받는 화면: 없음(픽업 예약 화면 한 곳 — 거절 안내 · 예약 완료 · 화면 열기 · 예약 현황 표)
- 영향을 받는 기능: OK · RP2 · RP3 · RP4 · RP5 · RP6 · PRIO · C1 · C2, 새 기능 「픽업 예약 화면이 열린다」(views.py:23-27)
  - 51줄을 바꾸면 이제 일요일 요청이 RP2 · RP3 · RP6 판단까지 가고, 월요일 요청은 RP1에서 멈춘다. 그래서 RP2 · RP3 · RP6 · OK · PRIO 모두 같은 사슬로 영향을 받는다.
- 체크리스트(notes/keep-3.md)에 없던 기능: OK · RP3 · RP4 · RP5 · RP6 · PRIO · 픽업 예약 화면이 열린다 → 3단계 체크리스트에 더한다.

## 5. 실행 경로 · 공유 자원 (충돌 점검용)

- 실행되는 화면: `/reservations/new/` 한 곳(GET 화면 열기 + 예약 현황 표, POST 거절 · 성공).
- 공용 헤더: new.html · done.html이 `base.html`을 extends하므로 `partials/header_extra.html`(회원 등급 선택 · 골드 배너) · `partials/nav_extra.html` · `catalog.context_processors.member`가 예약 화면에서도 실행된다. 이번 수정은 이 파일을 바꾸지 않는다.
- 공유 자원: `bakery/settings.py`(RESERVATION_* · TIME_ZONE · USE_TZ, 바꾸지 않음), `db.sqlite3`, 권한 파일, 매핑.
