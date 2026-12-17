"""문제 2 · ID 검사 — 매핑(notes/FEATURE_MAP.md)과 테스트 주석의 ID가 규칙대로 이어지는지 본다(CATALOG · PRICING 영역).

규칙: CLAUDE.md 「이름 규칙」 › 「기능 · 테스트 ID」. 공통 로직: catalog/tests/ids.py
"""

from django.test import SimpleTestCase

from catalog.tests import ids

DOMAINS = ("CATALOG", "PRICING")


class IdCheckTests(SimpleTestCase):
    # ID 검사: 기능 ID · 테스트 ID가 규칙의 형식을 따른다
    def test_ids_follow_format(self):
        errors = ids.format_errors(DOMAINS)
        self.assertEqual(errors, [], "\n".join(errors))

    # ID 검사: 같은 ID가 두 곳에 붙지 않는다(저장소 전체)
    def test_ids_are_unique(self):
        errors = ids.duplicate_errors()
        self.assertEqual(errors, [], "\n".join(errors))

    # ID 검사: 매핑의 테스트 칸과 테스트 주석이 서로 어긋나지 않는다
    def test_map_matches_test_comments(self):
        errors = ids.reference_errors(DOMAINS)
        self.assertEqual(errors, [], "\n".join(errors))
