"""채점 규칙 `lenient-v1` 검사(NFR9.3, FR4.5) — 지키는 코드(파서)보다 먼저 쓴 검사다.

A·B·C를 조건 인자 없이 같은 함수 하나로 읽는지, 첫 실행의 실제 답 3종이 같은 선택으로 읽히는지,
정규화 경계·형식 오류·확신 없음, 규칙 해시가 코드와 함께 바뀌는지 본다.
실행: .venv\\Scripts\\python.exe -m unittest tests.test_scoring -v
"""

from __future__ import annotations

import inspect
import unittest

from rsi.judge import predict
from rsi.judge.predict import parse_output


class ScoringRuleTests(unittest.TestCase):
    def test_first_run_real_answers_all_read_as_continue(self) -> None:
        # ITER-12 첫 실행에서 A·B·C가 실제로 낸 답 3종
        for text in ("continue\nconfidence: 0.9", "continue", "choice: continue\nconfidence: 1.0"):
            choice, _confidence, error = parse_output(text)
            self.assertEqual((choice, error), ("continue", False), text)

    def test_confidence_is_read_only_when_given(self) -> None:
        self.assertEqual(parse_output("continue\nconfidence: 0.9"), ("continue", 0.9, False))
        self.assertEqual(
            parse_output("continue"), ("continue", None, False)
        )  # 확신 없음 ≠ 형식 오류
        self.assertEqual(parse_output("switch\nconfidence: .7"), ("switch", 0.7, False))

    def test_confidence_out_of_range_is_no_confidence(self) -> None:
        self.assertEqual(parse_output("choice: switch\nconfidence: 1.5"), ("switch", None, False))

    def test_normalization_edges(self) -> None:
        cases = {
            "Continue.": "continue",
            "**switch**": "switch",
            '"continue"': "continue",
            "CHOICE : Switch": "switch",
            "  \n\nSWITCH!\nconfidence:0.25": "switch",
        }
        for text, expected in cases.items():
            choice, _confidence, error = parse_output(text)
            self.assertEqual((choice, error), (expected, False), repr(text))

    def test_choice_line_after_other_first_line(self) -> None:
        self.assertEqual(
            parse_output("Sure.\nChoice: Continue\nconfidence: 1\n"), ("continue", 1.0, False)
        )

    def test_both_words_on_first_line_is_format_error(self) -> None:
        for text in ("continue or switch", "choice: continue or switch\nconfidence: 0.5"):
            choice, _confidence, error = parse_output(text)
            self.assertEqual((choice, error), (None, True), text)

    def test_other_sentence_without_choice_line_is_format_error(self) -> None:
        for text in ("I would keep going with X.", "", "   \n  ", "confidence: 0.8"):
            choice, _confidence, error = parse_output(text)
            self.assertEqual((choice, error), (None, True), repr(text))

    def test_parser_takes_no_condition_argument(self) -> None:
        self.assertEqual(list(inspect.signature(parse_output).parameters), ["text"])

    def test_rule_name_and_hash_follow_the_code(self) -> None:
        self.assertEqual(predict.SCORING_RULE, "lenient-v1")
        source = predict.scoring_rule_source()
        self.assertIn("def parse_output", source)
        self.assertEqual(predict.scoring_rule_sha256(), predict.scoring_rule_sha256(source))
        changed = source.replace("continue", "keep_going", 1)
        self.assertNotEqual(predict.scoring_rule_sha256(changed), predict.scoring_rule_sha256())
        self.assertTrue(predict.scoring_rule_sha256().startswith("sha256:"))


if __name__ == "__main__":
    unittest.main()
