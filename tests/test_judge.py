"""판단 모델 부분 검사(FR4.1~FR4.3, FR5.1, ADR-008, NFR9): 출력 파싱(정상·형식 오류·확신 범위 밖),
기준선 ①·②, 프롬프트에 정답 없음, B 맥락 사례 해시 기록, C 학습 라벨이 TaskAnswer에서만 옴.

실제 모델은 부르지 않는다. 판단 모델 자리는 정해진 문자열을 돌려주는 대역이다.
실행: .venv/Scripts/python -m unittest tests.test_judge -v
"""

from __future__ import annotations

import re
import unittest
from pathlib import Path

from rsi.judge.predict import baseline_predictions, parse_output, predict_condition
from rsi.judge.prompt import build_prompt, load_template, render_case
from rsi.judge.train import build_training_examples
from rsi.paths import REPO_ROOT
from rsi.schema import TaskAnswer, TaskInput, case_list_hash

TEMPLATE = load_template(REPO_ROOT / "prompts/judge_v1.txt")
ANSWER_LINE = re.compile(r"^choice: (continue|switch)$", re.MULTILINE)


def task(task_id: str, x_p: list[float], y_p: list[float], role: str = "eval") -> TaskInput:
    return TaskInput(
        task_id=task_id,
        split_id="far-width",
        role=role,
        pair_id="base__width96",
        twin="a",
        knob="width",
        x_config="base",
        y_config="width96",
        x_settings={"n_embd": 64, "lr": 0.003},
        y_settings={"n_embd": 96, "lr": 0.003},
        seeds=[0, 1],
        x_p=x_p,
        y_p=y_p,
        p_steps=75,
        t_steps=300,
    )


def cases() -> list[dict]:
    rows = [
        task("train-1", [3.1, 3.2], [3.3, 3.4], "train"),
        task("train-2", [3.5, 3.6], [3.0, 3.1]),
    ]
    return [
        {**rows[0].to_dict(), "answer": "switch", "confidence": 0.75},
        {**rows[1].to_dict(), "answer": "continue", "confidence": 0.5625},
    ]


def fixed(text: str):
    return lambda prompts, _adapter: [text for _ in prompts]


class JudgeTests(unittest.TestCase):
    def test_parse_valid_output(self) -> None:
        self.assertEqual(parse_output("choice: switch\nconfidence: 0.8"), ("switch", 0.8, False))
        self.assertEqual(
            parse_output("Sure.\nChoice: Continue\nconfidence: 1\n"), ("continue", 1.0, False)
        )

    def test_parse_format_errors(self) -> None:
        # lenient-v1: 확신이 없는 것은 형식 오류가 아니다(확신 없음으로 따로 셈)
        self.assertEqual(parse_output("choice: switch"), ("switch", None, False))
        self.assertTrue(
            parse_output("choice: continue or switch\nconfidence: 0.5")[2]
        )  # 형식 되풀이
        self.assertTrue(parse_output("")[2])

    def test_parse_confidence_out_of_range(self) -> None:
        # lenient-v1: 범위 밖 확신은 "확신 없음"이고 선택은 그대로 읽힌다
        self.assertEqual(parse_output("choice: switch\nconfidence: 1.5"), ("switch", None, False))

    def test_baseline_one_always_continues(self) -> None:
        preds = baseline_predictions([task("e1", [3.0, 3.0], [2.0, 2.0])])
        b1 = [p for p in preds if p.condition == "baseline1"]
        self.assertEqual([p.choice for p in b1], ["continue"])

    def test_baseline_two_picks_lower_short_mean(self) -> None:
        inputs = [
            task("lower-y", [3.0, 3.2], [2.9, 3.0]),
            task("lower-x", [2.9, 3.0], [3.0, 3.2]),
            task("tie", [3.0, 3.0], [3.0, 3.0]),
        ]
        b2 = {
            p.task_id: p.choice for p in baseline_predictions(inputs) if p.condition == "baseline2"
        }
        self.assertEqual(b2, {"lower-y": "switch", "lower-x": "continue", "tie": "continue"})

    def test_prompts_carry_no_answer_for_the_task(self) -> None:
        eval_task = task("e1", [3.0, 3.1], [3.2, 3.3]).to_dict()
        plain = build_prompt(TEMPLATE, eval_task)
        self.assertEqual(ANSWER_LINE.findall(plain.text), [])
        with_cases = build_prompt(TEMPLATE, eval_task, cases())
        self.assertEqual(ANSWER_LINE.findall(with_cases.text), ["switch", "continue"])
        self.assertTrue(with_cases.text.endswith(TEMPLATE.format))
        self.assertIn("3.0, 3.1", plain.text)

    def test_b_records_hash_of_cases_actually_in_context(self) -> None:
        inputs = [task("e1", [3.0, 3.1], [3.2, 3.3])]
        seen: list[str] = []

        def generate(prompts: list[str], _adapter: Path | None) -> list[str]:
            seen.extend(prompts)
            return ["choice: switch\nconfidence: 0.6"]

        b = predict_condition("B", inputs, TEMPLATE, generate, cases=cases())
        a = predict_condition("A", inputs, TEMPLATE, fixed("nonsense"))
        self.assertEqual(b[0].context_case_hash, case_list_hash(["train-1", "train-2"]))
        self.assertIn(render_case(TEMPLATE, cases()[0], "switch"), seen[0])
        self.assertIn("choice: switch\nconfidence: 0.75", seen[0])  # 사례 확신 = 실측 값
        self.assertIsNone(a[0].context_case_hash)
        self.assertTrue(a[0].format_error)
        self.assertEqual(a[0].raw_text, "nonsense")

    def test_training_labels_come_only_from_task_answers(self) -> None:
        inputs = [
            task("t1", [3.1, 3.2], [3.3, 3.4], "train"),
            task("t2", [3.5, 3.6], [3.0, 3.1], "train"),
        ]
        answers = [TaskAnswer("t1", "switch", 0.75), TaskAnswer("t2", "continue", 1.0)]
        examples = build_training_examples(inputs, answers, ["t2", "t1"], lambda t: t["task_id"])
        self.assertEqual(
            examples,
            [
                ("t2", "choice: continue\nconfidence: 1.0"),
                ("t1", "choice: switch\nconfidence: 0.75"),
            ],
        )
        flipped = [TaskAnswer("t1", "continue", 0.4375), TaskAnswer("t2", "continue", 1.0)]
        relabeled = build_training_examples(inputs, flipped, ["t1"], lambda t: t["task_id"])
        self.assertEqual(relabeled[0][1], "choice: continue\nconfidence: 0.4375")
        with self.assertRaises(ValueError):
            build_training_examples(inputs, answers[:1], ["t1", "t2"], lambda t: t["task_id"])

    def test_lora_steps_fixed_or_per_case(self) -> None:
        from rsi.judge.train import lora_steps

        self.assertEqual(lora_steps({"steps": 30}, 9), 30)
        self.assertEqual(lora_steps({"steps": 30, "steps_per_case": 2}, 79), 158)
        self.assertEqual(lora_steps({"steps_per_case": 1.5}, 3), 5)  # 올림
        with self.assertRaises(ValueError):
            lora_steps({"steps_per_case": 2}, 0)


if __name__ == "__main__":
    unittest.main()
