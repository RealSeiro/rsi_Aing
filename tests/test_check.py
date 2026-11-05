"""scripts/check.py 검사. 실행: python -m unittest discover -s tests"""

import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import check  # noqa: E402

REQ_TEXT = (
    "역방향: C − B의 95% CI 상한이 0보다 작고, C − B ≤ −2%p.\n"
    "지지: C − B ≥ 5%p, CI > 0. 반박: |차이| < 2%p 또는 C가 기준선 ②를 못 이김.\n"
)


def make_repo(tmp: Path) -> Path:
    for name in check.REQUIRED:
        p = tmp / name
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text("x\n", encoding="utf-8")
    (tmp / "aidlc-docs/inception/01-requirements.md").write_text(REQ_TEXT, encoding="utf-8")
    return tmp


class CheckTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = make_repo(Path(self._tmp.name))

    def tearDown(self):
        self._tmp.cleanup()

    # 정상 경로
    def test_clean_repo_has_no_errors(self):
        errors = []
        check.required_files(self.root, errors)
        check.frozen_criteria(self.root, errors)
        check.markdown_links(self.root, errors)
        check.prompt_principle(self.root, errors)
        self.assertEqual(errors, [])

    # 필수 파일 누락
    def test_missing_required_file(self):
        (self.root / "context/lessons.md").unlink()
        errors = []
        check.required_files(self.root, errors)
        self.assertTrue(any("context/lessons.md" in e for e in errors))

    # 동결 판정 문구가 바뀌면 잡는다
    def test_changed_frozen_criteria_detected(self):
        (self.root / "aidlc-docs/inception/01-requirements.md").write_text(
            REQ_TEXT.replace("5%p", "3%p"), encoding="utf-8"
        )
        errors = []
        check.frozen_criteria(self.root, errors)
        self.assertTrue(any("5%p" in e for e in errors))

    # 역방향 판정 문구(C − B ≤ −2%p)를 바꾸면 잡는다
    def test_changed_reverse_criterion_detected(self):
        (self.root / "aidlc-docs/inception/01-requirements.md").write_text(
            REQ_TEXT.replace("C − B ≤ −2%p", "C − B ≤ −1%p"), encoding="utf-8"
        )
        errors = []
        check.frozen_criteria(self.root, errors)
        self.assertEqual(len(errors), 1)
        self.assertIn("−2%p", errors[0])

    # 깨진 링크는 잡고, 코드 블록·외부 URL·path:line 링크는 통과
    def test_markdown_links(self):
        (self.root / "doc.md").write_text(
            "[ok](README.md) [ok2](README.md:3) [web](https://example.com)\n"
            "```\n[ignored](nope.md)\n```\n[bad](missing.md)\n",
            encoding="utf-8",
        )
        errors = []
        check.markdown_links(self.root, errors)
        self.assertEqual(len(errors), 1)
        self.assertIn("missing.md", errors[0])

    # audit: 추가는 허용, 기존 항목 수정은 잡는다
    def test_audit_append_allowed(self):
        audit = self.root / "aidlc-docs/audit.md"
        audit.write_text("## ITER-0\n- a\n## ITER-1\n- b\n", encoding="utf-8")
        errors = []
        check.audit_append_only(self.root, errors, committed="## ITER-0\n- a\n")
        self.assertEqual(errors, [])

    def test_audit_edit_detected(self):
        audit = self.root / "aidlc-docs/audit.md"
        audit.write_text("## ITER-0\n- 바뀐 내용\n", encoding="utf-8")
        errors = []
        check.audit_append_only(self.root, errors, committed="## ITER-0\n- a\n")
        self.assertEqual(len(errors), 1)

    def test_audit_crlf_is_not_an_edit(self):
        audit = self.root / "aidlc-docs/audit.md"
        audit.write_bytes(b"## ITER-0\r\n- a\r\n## ITER-1\r\n")
        errors = []
        check.audit_append_only(self.root, errors, committed="## ITER-0\n- a\n")
        self.assertEqual(errors, [])

    # 1순위 원칙: 프롬프트에 판단 문턱·원리가 들어가면 잡는다
    def test_prompt_with_threshold_flagged(self):
        p = self.root / "prompts/decide.txt"
        p.parent.mkdir(parents=True)
        p.write_text("짧은 결과 차이가 문턱보다 작으면 계속하라\n", encoding="utf-8")
        errors = []
        check.prompt_principle(self.root, errors)
        self.assertGreaterEqual(len(errors), 1)

    def test_neutral_prompt_passes(self):
        p = self.root / "prompts/decide.txt"
        p.parent.mkdir(parents=True)
        p.write_text(
            "설정 X와 Y, 짧은 예산 결과: {x}, {y}. 답: X 계속 또는 Y로 전환, 확신 0~1.\n",
            encoding="utf-8",
        )
        errors = []
        check.prompt_principle(self.root, errors)
        self.assertEqual(errors, [])


if __name__ == "__main__":
    unittest.main()
