# 문제 3 코드 리뷰 — review-diff (fixed-2 이후, 커밋 전 변경)

판정: **필수 수정 없음.** 바뀐 파일은 `reservations/views.py` 하나, 하루 한도 합계는 서울 날짜 기준, 규칙 판단 순서와 안내 문구는 그대로다. `check.py 3`: 영향 범위 기능 9개 중 테스트 없는 기능 0개 · 회귀 7/7 · 재현 2/2 · test_3_ids.py 3/3.

## 확인한 결과

| 확인할 것 | 결과 | 근거 |
|---|---|---|
| 1. 「수정 파일」만 바뀌었나 | 지킴 | `git status` → ` M reservations/views.py` 하나, 새 파일 없음. CONTRACT-3 「수정 파일」과 같음 |
| 1. 테스트 · 검증 기준 · 검증 도구 그대로 | 그대로 | `git diff baseline-3 --stat -- reservations/tests harness catalog/tests` 비어 있음 |
| 1. 건드리지 않을 파일(settings · status · models · seeding · 템플릿) | 그대로 | RESERVATION_* 숫자도 그대로 |
| 2. 영향 범위 기능의 테스트 | 통과 | 회귀 7개(OK 2 · RP2~RP6 · PRIO) 통과 |
| 2. 판단 순서(제약 1) | 그대로 | views.py:47-75 elif 사슬 순서 그대로. 바뀐 곳은 51줄 조건식과 65-73줄 합계 계산뿐. PRIO 통과 |
| 2. 안내 문구 · 숫자(제약 3) | 그대로 | f-string 변경 없음 |
| 2. 하루 한도 날짜 경계 | 서울 기준 | TIME_ZONE="Asia/Seoul" · USE_TZ=True, `make_aware(combine(pickup_date, time.min))`로 [그날 00:00, 다음 날 00:00) 반열린 구간. 42줄 pickup_at · status.py:25와 같은 기준 |
| 2. 휴무 요일 | 규칙과 같음 | `pickup_date.weekday()`(0 = 월요일) ↔ closed_weekday(0 = 월요일) |
| 2. 금지 방법 · 데이터 맞춤 분기 | 없음 | 한도는 DailyCapacity · RESERVATION_DEFAULT_DAILY_LIMIT에서 읽음 |
| 2. 저장 · 알림(제약 2) | 그대로 | 저장 코드 변경 없음, OK 테스트 통과 |
| 3. 완료 조건: 세 경우 | 채움 | 재현 C1 · C2 통과, 측정 규칙과 같은 경우 5/5(전 2/5) |
| 3. 완료 조건: 나머지 규칙 그대로 | 채움 | 회귀 7/7 |

## 지적

| 구분 | 파일:줄 | 내용 | 고칠 방법 |
|---|---|---|---|
| 필수 수정 | 없음 | 없음 | 없음 |
| 참고 | reservations/views.py:66-67 · test_3_problem.py C2 | 날짜 경계는 코드상 맞지만, C2 테스트 · 측정이 11:00 · 12:00 예약이라 경계를 UTC로 잘못 바꾸는 회귀는 잡지 못한다(서울 08:00 = UTC 전날 23:00) | baseline-3 뒤로 테스트는 고치지 않는다. 다음 테스트 작성 때 「같은 날 08:00에 10개가 있을 때 12:00에 3개는 거절」 경계 사례를 넣는다 |
| 참고 | notes/FEATURE_MAP.md F-PICKUP-006 | 바뀐 파일이 매핑에 이미 있어 갱신할 것 없음 | 없음 |

---

# 두 번째 리뷰 — code-review(Matt Pocock), 범위 fixed-2...HEAD

결론: **필수 수정 없음.** Standards 0건 · Spec 0건, 참고 2건. 범위 안 커밋은 `87fea5a 문제 3 수정` 하나, 앱 변경은 reservations/views.py(+7 −2)뿐. `check.py 3`: 회귀 7/7 · 재현 2/2 · test_3_ids.py 3/3 · 테스트 없는 기능 0개.

- Standards(CLAUDE.md): 수정 파일만 고침, 데이터 맞춤 분기 · 상수 없음(한도는 DailyCapacity · RESERVATION_DEFAULT_DAILY_LIMIT), 판단 순서(views.py:47-75) · 안내 문구 · 저장 · 알림 그대로.
- Spec(docs/request-3.md · rules-3.md · CONTRACT-3.md): RP1 — views.py:51 `weekday()`가 0 = 월요일 기준이라 E2(월 거절) · E3(일 완료) 만족. RP6 — views.py:66-71이 서울 [그날 00:00, 다음 날 00:00) 합계, 42줄 · status.py:25와 같은 날짜 경계, E8 · E9 · 「다른 날은 세지 않는다」 만족. 나머지 규칙 그대로(회귀 7/7).

| 구분 | 축 | 파일:줄 | 내용 | 고칠 방법 |
|---|---|---|---|---|
| 필수 수정 | - | 없음 | 없음 | 없음 |
| 참고 | Standards(possible Duplicated Code) | reservations/views.py:42 · 66 · 67 | `timezone.make_aware(datetime.datetime.combine(...))`가 한 함수에 세 번 | 원하면 같은 파일에 「그날 하루 구간」 도우미를 둔다. 동작은 맞으니 선택 |
| 참고 | Spec(테스트 보강) | views.py:66-70 ↔ test_3_problem.py C2 | C2 테스트 · 측정이 11:00 · 12:00만 써서 경계를 UTC로 잘못 바꾸는 회귀는 못 잡는다(review-diff 참고와 같음) | 다음 테스트 작성 때 「같은 날 08:00에 10개 + 12:00에 3개 → 거절」 사례 추가 |

반영 판단: 필수 수정이 없어 이번에는 고치지 않는다.
