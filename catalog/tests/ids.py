"""ID 검사의 공통 로직 — 매핑(notes/FEATURE_MAP.md)과 테스트 바로 위 주석의 ID를 맞춰 본다.

테스트 파일이 아니라 `catalog/tests/test_2_ids.py` · `reservations/tests/test_3_ids.py`가 부르는 도구다.
ID 규칙은 CLAUDE.md 「이름 규칙」 › 「기능 · 테스트 ID」에 있다. 함수마다 어긋난 곳을 사람이 읽는 문장 목록으로 돌려준다(빈 목록 = 통과).
"""

import re
from pathlib import Path

APP = Path(__file__).resolve().parents[2]
MAP_FILE = APP / "notes" / "FEATURE_MAP.md"
TEST_DIRS = [APP / "catalog" / "tests", APP / "reservations" / "tests"]

DOMAINS = ("CATALOG", "PRICING", "PICKUP", "COMMON")
TYPES = ("FUNC", "REG", "INT", "PERF")
FEATURE_ID = re.compile(rf"^F-({'|'.join(DOMAINS)})-(\d{{3}})$")
TEST_ID = re.compile(rf"^T-({'|'.join(DOMAINS)})-(\d{{3}})-({'|'.join(TYPES)})-(\d{{3}})$")
ANY_ID = re.compile(r"(?<![\w-])[FT]-[A-Z]+(?:-[A-Z0-9]+)+")
TEST_DEF = re.compile(r"^\s*def (test_\w+)\s*\(")


def _domain(id_):
    parts = id_.split("-")
    return parts[1] if len(parts) > 1 else ""


def _feature_of(test_id):
    """T-PRICING-004-FUNC-001 → F-PRICING-004"""
    found = TEST_ID.match(test_id)
    return f"F-{found.group(1)}-{found.group(2)}" if found else None


def map_rows():
    """매핑 표의 행: [{"feature": ID, "tests": [(테스트 ID, 함수 이름)], "line": 줄 번호}]."""
    rows, in_map = [], False
    for number, line in enumerate(MAP_FILE.read_text(encoding="utf-8").splitlines(), 1):
        if line.startswith("## "):
            in_map = line.strip() == "## 매핑"
            continue
        cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
        if not in_map or not line.startswith("|") or len(cells) < 4 or not cells[0].startswith(("F-", "T-")):
            continue
        tests = []
        for entry in filter(None, (part.strip() for part in cells[3].split("<br>"))):
            test_id, _, name = (part.strip() for part in entry.partition("→"))
            tests.append((test_id, name))
        rows.append({"feature": cells[0], "tests": tests, "line": number})
    return rows


def test_functions():
    """테스트 파일의 테스트 함수: [{"name", "file", "ids": 바로 위 주석의 ID 목록}]."""
    found = []
    for folder in TEST_DIRS:
        for file in sorted(folder.glob("test_*.py")):
            lines = file.read_text(encoding="utf-8").splitlines()
            for index, line in enumerate(lines):
                match = TEST_DEF.match(line)
                if not match:
                    continue
                above = lines[index - 1].strip() if index else ""
                ids = ANY_ID.findall(above) if above.startswith("#") else []
                found.append({"name": match.group(1), "file": file.relative_to(APP).as_posix(), "ids": ids})
    return found


def _in(domains, id_):
    return _domain(id_) in domains or _domain(id_) not in DOMAINS


def format_errors(domains):
    """형식: 기능 ID · 테스트 ID가 규칙 꼴인가, 테스트 ID의 기능 부분이 그 기능과 같은가."""
    errors = []
    for row in map_rows():
        if _in(domains, row["feature"]) and not FEATURE_ID.match(row["feature"]):
            errors.append(f"매핑 {row['line']}줄: 기능 ID 형식이 아니다 — {row['feature']}")
        for test_id, name in row["tests"]:
            if not _in(domains, test_id):
                continue
            if not TEST_ID.match(test_id):
                errors.append(f"매핑 {row['line']}줄: 테스트 ID 형식이 아니다 — {test_id}")
            elif _feature_of(test_id) != row["feature"]:
                errors.append(f"매핑 {row['line']}줄: {test_id}가 다른 기능의 번호다(행은 {row['feature']})")
            if not name:
                errors.append(f"매핑 {row['line']}줄: {test_id}에 테스트 이름이 없다(`ID → 이름`)")
    for test in test_functions():
        for id_ in test["ids"]:
            if _in(domains, id_) and not (FEATURE_ID.match(id_) or TEST_ID.match(id_)):
                errors.append(f"{test['file']} {test['name']}: 주석의 ID 형식이 아니다 — {id_}")
        features = [id_ for id_ in test["ids"] if id_.startswith("F-")]
        for id_ in (i for i in test["ids"] if i.startswith("T-") and TEST_ID.match(i)):
            if _in(domains, id_) and features and _feature_of(id_) not in features:
                errors.append(f"{test['file']} {test['name']}: {id_}가 주석의 기능 ID({', '.join(features)})와 다르다")
    return errors


def duplicate_errors():
    """중복: 기능 ID는 매핑에 한 행, 테스트 ID는 매핑에 한 번 · 테스트 주석에 한 번만 나온다(저장소 전체)."""
    errors = []
    seen_features, seen_map_tests, seen_comment_tests = {}, {}, {}
    for row in map_rows():
        if row["feature"] in seen_features:
            errors.append(f"매핑: 기능 ID {row['feature']}가 {seen_features[row['feature']]}줄과 {row['line']}줄에 두 번 있다")
        seen_features.setdefault(row["feature"], row["line"])
        for test_id, _ in row["tests"]:
            if test_id in seen_map_tests:
                errors.append(f"매핑: 테스트 ID {test_id}가 두 번 있다({seen_map_tests[test_id]}줄 · {row['line']}줄)")
            seen_map_tests.setdefault(test_id, row["line"])
    for test in test_functions():
        for id_ in (i for i in test["ids"] if i.startswith("T-")):
            where = f"{test['file']} {test['name']}"
            if id_ in seen_comment_tests:
                errors.append(f"테스트 주석: {id_}가 두 테스트에 붙어 있다({seen_comment_tests[id_]} · {where})")
            seen_comment_tests.setdefault(id_, where)
    return errors


def reference_errors(domains):
    """참조: 매핑의 테스트 칸과 테스트 주석이 서로를 가리키는가. 테스트 칸이 빈 행(테스트를 만들기 전)은 건너뛴다."""
    errors = []
    rows = map_rows()
    tests = test_functions()
    by_name = {}
    for test in tests:
        by_name.setdefault(test["name"], []).append(test)
    listed = {}
    for row in rows:
        if not _in(domains, row["feature"]):
            continue
        for test_id, name in row["tests"]:
            listed[test_id] = (row["feature"], name)
            candidates = by_name.get(name, [])
            if not candidates:
                errors.append(f"매핑 {row['line']}줄: {test_id} → {name} 테스트가 없다(끊어진 참조)")
            elif not any(test_id in c["ids"] or not c["ids"] for c in candidates):
                errors.append(f"매핑 {row['line']}줄: {name} 바로 위 주석에 {test_id}가 없다")
    features = {row["feature"] for row in rows}
    for test in tests:
        for id_ in test["ids"]:
            if not _in(domains, id_):
                continue
            where = f"{test['file']} {test['name']}"
            if id_.startswith("F-") and id_ not in features:
                errors.append(f"{where}: 기능 {id_}가 매핑에 없다")
            if id_.startswith("T-"):
                if id_ not in listed:
                    errors.append(f"{where}: 테스트 {id_}가 매핑의 테스트 칸에 없다")
                elif listed[id_][1] != test["name"]:
                    errors.append(f"{where}: 매핑에는 {id_} → {listed[id_][1]}로 적혀 있다")
    return errors
