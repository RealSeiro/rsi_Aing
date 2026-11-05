"""세계 검사(FR1.1, FR1.2, NFR5.6, NFR6.1).

설정 읽기, 변형 적용, 같은 시드 같은 손실, 행 수, 실패 행 보존.

아주 짧은 글과 아주 짧은 스텝으로 작은 GPT를 돌린다(몇 초).
실행: .venv/Scripts/python -m unittest tests.test_world -v
"""

from __future__ import annotations

import math
import tempfile
import unittest
from pathlib import Path

import pandas as pd

from rsi.paths import REPO_ROOT
from rsi.schema import SchemaError, WorldConfig, load_config
from rsi.world.model import corpus_from_text, run_one
from rsi.world.runner import build_world

TEXT = "the quick brown fox jumps over the lazy dog. " * 300
TINY_BASE = {
    "n_layer": 1,
    "n_embd": 16,
    "n_head": 2,
    "block": 16,
    "batch": 4,
    "lr": 0.003,
    "wd": 0.0,
    "sched": "const",
    "act": "gelu",
    "tie": False,
}


def tiny_world(**knobs: dict) -> WorldConfig:
    return WorldConfig.from_dict(
        {
            "device": "cpu",
            "threads": 2,
            "eval_chars": 2000,
            "seeds": [0, 1],
            "budgets": {"P": 2, "T": 8},
            "base": TINY_BASE,
            "knobs": knobs or {"lr": {"lr_x2": {"lr": 0.006}}},
        }
    )


class WorldTests(unittest.TestCase):
    def test_skeleton_and_six_knob_configs_use_same_format(self) -> None:
        skeleton = WorldConfig.from_dict(load_config(REPO_ROOT / "configs/skeleton.json")["world"])
        six = WorldConfig.from_dict(
            load_config(REPO_ROOT / "configs/example_six_knobs.json")["world"]
        )
        self.assertEqual(sorted(skeleton.knobs), ["lr", "width"])
        self.assertEqual(len(six.knobs), 6)
        self.assertEqual(len(skeleton.configs()), 5)

    def test_variant_changes_only_its_own_knob(self) -> None:
        world = WorldConfig.from_dict(load_config(REPO_ROOT / "configs/skeleton.json")["world"])
        wide = world.settings("width96")
        self.assertEqual(wide["n_embd"], 96)
        self.assertEqual(
            {k: v for k, v in wide.items() if k != "n_embd"},
            {k: v for k, v in world.base.items() if k != "n_embd"},
        )
        self.assertEqual(world.members("width"), ["base", "width96", "width48"])

    def test_invalid_config_is_rejected(self) -> None:
        raw = {
            "seeds": [0, 1],
            "budgets": {"P": 5, "T": 10},  # T < 4P
            "base": TINY_BASE,
            "knobs": {"lr": {"lr_x2": {"lr": 0.006}}},
        }
        with self.assertRaises(SchemaError):
            WorldConfig.from_dict(raw)
        raw["budgets"] = {"P": 2, "T": 8}
        raw["knobs"] = {"lr": {"lr_x2": {"dropout": 0.1}}}  # base에 없는 값
        with self.assertRaises(SchemaError):
            WorldConfig.from_dict(raw)

    def test_same_seed_gives_same_loss(self) -> None:
        corpus = corpus_from_text(TEXT)
        first = run_one(TINY_BASE, 3, 3, corpus, 2000)
        second = run_one(TINY_BASE, 3, 3, corpus, 2000)
        other = run_one(TINY_BASE, 4, 3, corpus, 2000)
        self.assertEqual(first, second)
        self.assertNotEqual(first, other)

    def test_row_count_is_configs_times_seeds_times_two(self) -> None:
        world = tiny_world()
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "world.parquet"
            rows = build_world(world, corpus_from_text(TEXT), out, log=lambda _m: None)
            table = pd.read_parquet(out)
        self.assertEqual(len(rows), len(world.configs()) * len(world.seeds) * 2)
        self.assertEqual(len(table), len(rows))
        self.assertFalse(table.isna().any().any())
        self.assertEqual(sorted(table["budget"].unique()), ["P", "T"])

    def test_failed_row_is_kept_not_deleted(self) -> None:
        world = tiny_world(width={"bad_width": {"n_embd": 15}})  # 15는 머리 2개로 안 나뉨
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "world.parquet"
            build_world(world, corpus_from_text(TEXT), out, log=lambda _m: None)
            table = pd.read_parquet(out)
        bad = table[table["config_id"] == "bad_width"]
        self.assertEqual(len(bad), 4)
        self.assertTrue(bad["failed"].all())
        self.assertTrue(all(bad["error"].str.len() > 0))
        self.assertTrue(all(math.isnan(v) for v in bad["val_bpc"]))
        good = table[table["config_id"] == "base"]
        self.assertFalse(good["failed"].any())


if __name__ == "__main__":
    unittest.main()
