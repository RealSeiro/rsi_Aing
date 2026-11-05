"""파일 형식 정의 — 단위 사이의 약속(ADR-001: 단계 사이는 parquet·JSON 파일로만 주고받는다).

목적: 손잡이 설정(WorldConfig, 종류 수와 상관없이 같은 형식), 세계 표 행(RunRecord),
      과제 입력(TaskInput, 정답 없음), 정답(TaskAnswer), 분할(Split), 봉인 시드(SealedSeeds),
      사례 목록(CaseList), 어댑터 기록(AdapterRecord), 예측(Prediction), 판정(Verdict)의
      형식과 읽기·검증 함수를 한곳에 둔다.
실행: 직접 실행하지 않는다. 모든 부품이 이 모듈로 파일을 읽고 쓴다.
결과 위치: 이 모듈은 파일을 정하지 않는다. 경로는 `rsi.paths`가 정한다.

규칙: `from_dict`는 모르는 필드를 거부한다.
      그래서 TaskInput에는 T 결과·정답 필드를 둘 수 없다(NFR1.1).
"""

from __future__ import annotations

import hashlib
import json
import math
from collections.abc import Iterable
from dataclasses import MISSING, asdict, dataclass, field, fields
from pathlib import Path
from typing import Any

CHOICES = ("continue", "switch")
BUDGETS = ("P", "T")
ROLES = ("train", "eval")
TWINS = ("a", "b")
CONDITIONS = ("A", "B", "C", "baseline1", "baseline2")
VERDICT_LABELS = ("reverse", "support", "refute", "weak")
BASE_CONFIG_ID = "base"
REQUIRED_BASE_KEYS = (
    "n_layer",
    "n_embd",
    "n_head",
    "block",
    "batch",
    "lr",
    "wd",
    "sched",
    "act",
    "tie",
)


class SchemaError(ValueError):
    """파일 형식이 약속과 다를 때 낸다. 숨기지 않고 어느 파일·어느 필드인지 적는다."""


# ---------------------------------------------------------------- 파일 읽기·쓰기


def canonical_json(obj: Any) -> str:
    """같은 내용이면 같은 문자열(키 정렬, 한국어 그대로). 해시 재현성(NFR4.2)에 쓴다."""
    return json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def write_json(path: Path, obj: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    text = json.dumps(obj, ensure_ascii=False, sort_keys=True, indent=2) + "\n"
    path.write_text(text, encoding="utf-8", newline="\n")


def read_json(path: Path) -> Any:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise SchemaError(f"{path}: JSON 형식 오류: {exc}") from exc


def write_jsonl(path: Path, rows: Iterable[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    lines = [json.dumps(row, ensure_ascii=False, sort_keys=True) for row in rows]
    path.write_text("".join(line + "\n" for line in lines), encoding="utf-8", newline="\n")


def read_jsonl(path: Path) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
        if not line.strip():
            continue
        try:
            rows.append(json.loads(line))
        except json.JSONDecodeError as exc:
            raise SchemaError(f"{path}:{number}: JSON 줄 형식 오류: {exc}") from exc
    return rows


def sha256_bytes(data: bytes) -> str:
    return "sha256:" + hashlib.sha256(data).hexdigest()


def sha256_text(text: str) -> str:
    return sha256_bytes(text.encode("utf-8"))


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return "sha256:" + digest.hexdigest()


def case_list_hash(case_ids: Iterable[str]) -> str:
    """사례 ID 집합의 해시. 순서와 상관없이 같은 집합이면 같은 값(NFR1.4)."""
    return sha256_text("\n".join(sorted(case_ids)))


def _strict_fields(cls: type, data: dict[str, Any], where: str) -> dict[str, Any]:
    if not isinstance(data, dict):
        raise SchemaError(f"{where}: 객체(dict)가 아님: {type(data).__name__}")
    names = {f.name for f in fields(cls)}
    unknown = sorted(set(data) - names)
    if unknown:
        raise SchemaError(f"{where}: 허용되지 않은 필드 {unknown}")
    required = {
        f.name for f in fields(cls) if f.default is MISSING and f.default_factory is MISSING
    }
    missing = sorted(required - set(data))
    if missing:
        raise SchemaError(f"{where}: 필수 필드 없음 {missing}")
    return dict(data)


def _require(condition: bool, message: str) -> None:
    if not condition:
        raise SchemaError(message)


def _finite(value: Any) -> bool:
    return isinstance(value, int | float) and not isinstance(value, bool) and math.isfinite(value)


# ---------------------------------------------------------------- 세계 설정


@dataclass(frozen=True)
class KnobVariant:
    """기준 설정에서 손잡이 하나만 바꾼 변형. 설정 값만 담는다(손잡이의 성질 설명 없음, FR1.1)."""

    knob: str
    name: str
    overrides: dict[str, Any]

    @property
    def config_id(self) -> str:
        return self.name


@dataclass(frozen=True)
class WorldConfig:
    """손잡이 종류·변형 설정. 종류 2개(첫 줄기)와 6개(본 실행)가 같은 형식이다(NFR5.6)."""

    data: str
    device: str
    threads: int | None
    eval_chars: int
    seeds: tuple[int, ...]
    budgets: dict[str, int]
    base: dict[str, Any]
    knobs: dict[str, tuple[KnobVariant, ...]]

    @classmethod
    def from_dict(cls, raw: dict[str, Any]) -> WorldConfig:
        where = "world 설정"
        _require(isinstance(raw, dict), f"{where}: 객체가 아님")
        allowed = {"data", "device", "threads", "eval_chars", "seeds", "budgets", "base", "knobs"}
        unknown = sorted(set(raw) - allowed)
        _require(not unknown, f"{where}: 허용되지 않은 필드 {unknown}")
        base = dict(raw.get("base") or {})
        missing = [k for k in REQUIRED_BASE_KEYS if k not in base]
        _require(not missing, f"{where}: base에 필요한 값 없음 {missing}")
        seeds = tuple(raw.get("seeds") or ())
        _require(
            len(seeds) >= 2 and all(isinstance(s, int) and s >= 0 for s in seeds),
            f"{where}: seeds는 0 이상 정수 2개 이상이어야 함: {seeds}",
        )
        _require(len(set(seeds)) == len(seeds), f"{where}: seeds 중복: {seeds}")
        budgets = dict(raw.get("budgets") or {})
        _require(set(budgets) == set(BUDGETS), f"{where}: budgets는 P와 T만: {budgets}")
        _require(
            all(isinstance(v, int) and v > 0 for v in budgets.values()),
            f"{where}: 예산은 양의 정수 스텝: {budgets}",
        )
        _require(budgets["T"] >= 4 * budgets["P"], f"{where}: T ≥ 4P 이어야 함: {budgets}")
        knobs = cls._parse_knobs(raw.get("knobs") or {}, base, where)
        eval_chars = raw.get("eval_chars", 40000)
        _require(isinstance(eval_chars, int) and eval_chars > 0, f"{where}: eval_chars 오류")
        threads = raw.get("threads")
        _require(threads is None or (isinstance(threads, int) and threads > 0), "threads 오류")
        return cls(
            data=str(raw.get("data", "data/tinyshakespeare.txt")),
            device=str(raw.get("device", "cpu")),
            threads=threads,
            eval_chars=eval_chars,
            seeds=seeds,
            budgets=budgets,
            base=base,
            knobs=knobs,
        )

    @staticmethod
    def _parse_knobs(
        raw_knobs: dict[str, Any], base: dict[str, Any], where: str
    ) -> dict[str, tuple[KnobVariant, ...]]:
        _require(isinstance(raw_knobs, dict) and raw_knobs, f"{where}: knobs가 비어 있음")
        knobs: dict[str, tuple[KnobVariant, ...]] = {}
        seen = {BASE_CONFIG_ID}
        for knob, variants in raw_knobs.items():
            _require(isinstance(variants, dict) and variants, f"{where}: {knob} 변형 없음")
            parsed = []
            for name, overrides in variants.items():
                _require(name not in seen, f"{where}: 설정 이름 중복 또는 예약어: {name}")
                seen.add(name)
                _require(isinstance(overrides, dict) and overrides, f"{where}: {name} 값 없음")
                unknown = sorted(set(overrides) - set(base))
                _require(not unknown, f"{where}: {name}이 base에 없는 값을 바꿈 {unknown}")
                parsed.append(KnobVariant(knob=knob, name=name, overrides=dict(overrides)))
            knobs[knob] = tuple(parsed)
        return knobs

    def configs(self) -> list[tuple[str, str, dict[str, Any]]]:
        """(config_id, knob, 전체 설정 값) 목록. 기준 설정이 맨 앞(knob 이름 'base')."""
        out = [(BASE_CONFIG_ID, BASE_CONFIG_ID, dict(self.base))]
        for knob, variants in self.knobs.items():
            for variant in variants:
                out.append((variant.config_id, knob, {**self.base, **variant.overrides}))
        return out

    def settings(self, config_id: str) -> dict[str, Any]:
        for cid, _knob, settings in self.configs():
            if cid == config_id:
                return settings
        raise SchemaError(f"모르는 설정: {config_id}")

    def members(self, knob: str) -> list[str]:
        """손잡이 종류 하나의 설정 ID들: 기준 + 그 종류의 변형들."""
        if knob not in self.knobs:
            raise SchemaError(f"모르는 손잡이 종류: {knob} (있는 종류: {sorted(self.knobs)})")
        return [BASE_CONFIG_ID] + [v.config_id for v in self.knobs[knob]]


def load_config(path: Path) -> dict[str, Any]:
    """실행 설정 파일 전체를 읽고 world 부분을 검증한다."""
    raw = read_json(path)
    _require(isinstance(raw, dict), f"{path}: 설정이 객체가 아님")
    for section in ("world", "tasks", "judge", "evaluate"):
        _require(section in raw, f"{path}: '{section}' 절이 없음")
    WorldConfig.from_dict(raw["world"])
    return raw


# ---------------------------------------------------------------- 세계 표


@dataclass(frozen=True)
class RunRecord:
    """세계 표 한 행. 실패한 실행도 지우지 않고 failed=True와 오류를 남긴다(NFR6.1)."""

    config_id: str
    knob: str
    variant: str
    seed: int
    budget: str
    steps: int
    val_bpc: float
    failed: bool
    error: str
    seconds: float

    def __post_init__(self) -> None:
        _require(self.budget in BUDGETS, f"RunRecord: budget는 P/T: {self.budget}")
        _require(isinstance(self.failed, bool), "RunRecord: failed는 참/거짓")
        if not self.failed:
            _require(_finite(self.val_bpc), f"RunRecord: 성공 행의 val_bpc가 수가 아님: {self}")

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> RunRecord:
        return cls(**_strict_fields(cls, data, "RunRecord"))

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


# ---------------------------------------------------------------- 과제


@dataclass(frozen=True)
class TaskInput:
    """과제 입력. 정답·T 결과 필드는 없다. 모르는 필드가 있으면 만들 때 거부한다(NFR1.1)."""

    task_id: str
    split_id: str
    role: str
    pair_id: str
    twin: str
    knob: str
    x_config: str
    y_config: str
    x_settings: dict[str, Any]
    y_settings: dict[str, Any]
    seeds: list[int]
    x_p: list[float]
    y_p: list[float]
    p_steps: int
    t_steps: int

    def __post_init__(self) -> None:
        where = f"TaskInput {self.task_id}"
        _require(self.role in ROLES, f"{where}: role은 train/eval")
        _require(self.twin in TWINS, f"{where}: twin은 a/b")
        _require(self.x_config != self.y_config, f"{where}: X와 Y가 같음")
        _require(len(self.x_p) == len(self.seeds) == len(self.y_p), f"{where}: P 결과 수 불일치")
        _require(all(_finite(v) for v in self.x_p + self.y_p), f"{where}: P 결과가 수가 아님")

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> TaskInput:
        return cls(**_strict_fields(cls, data, f"TaskInput {data.get('task_id', '?')}"))

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True)
class TaskAnswer:
    """정답: X와 Y 중 T(긴 예산) 시드 평균 손실이 낮은 쪽. continue = X가 낮음.

    confidence(NFR1.9, 규칙 measured-pairwise-v1): T 결과의 (X 시드, Y 시드) 짝 중 정답 쪽이 더 낮은
    짝의 비율(실측). 학습 과제만 채운다. 평가 과제는 None이고 파일에도 쓰지 않는다(누출 방지).
    """

    task_id: str
    answer: str
    confidence: float | None = None

    def __post_init__(self) -> None:
        _require(self.answer in CHOICES, f"TaskAnswer {self.task_id}: answer는 {CHOICES}")
        if self.confidence is not None:
            _require(
                _finite(self.confidence) and 0.0 <= self.confidence <= 1.0,
                f"TaskAnswer {self.task_id}: confidence는 0~1: {self.confidence}",
            )

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> TaskAnswer:
        return cls(**_strict_fields(cls, data, f"TaskAnswer {data.get('task_id', '?')}"))

    def to_dict(self) -> dict[str, Any]:
        """확신이 없으면(평가 과제) 칸 자체를 쓰지 않는다."""
        out = asdict(self)
        if out["confidence"] is None:
            del out["confidence"]
        return out


@dataclass(frozen=True)
class Split:
    """공개 분할 정보. 봉인된 평가 시드 조합은 여기에 넣지 않는다(NFR1.3)."""

    split_id: str
    kind: str
    held_out_knob: str
    held_out_configs: list[str]
    train_seed_combos: list[list[int]]
    split_seed: int

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> Split:
        return cls(**_strict_fields(cls, data, "Split"))

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True)
class SealedSeeds:
    """봉인된 평가 시드 조합. 과제 생성과 구멍 검사만 읽는다(ADR-006)."""

    split_id: str
    eval_seed_combos: list[list[int]]

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> SealedSeeds:
        return cls(**_strict_fields(cls, data, "SealedSeeds"))

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True)
class CaseList:
    """B와 C가 함께 쓰는 사례 목록(ADR-003). case_ids 순서 = B 맥락의 예시 순서.

    cases에는 사례마다 학습 TaskInput 내용과 실제 정답(answer)이 들어 있다(B 맥락용).
    sha256은 순서와 상관없는 ID 집합 해시다.
    """

    split_id: str
    kind: str
    model: str
    case_ids: list[str]
    sha256: str
    token_count: int
    token_budget: int
    cases: list[dict[str, Any]] = field(default_factory=list)

    def __post_init__(self) -> None:
        _require(len(set(self.case_ids)) == len(self.case_ids), "CaseList: 사례 ID 중복")
        _require(
            self.sha256 == case_list_hash(self.case_ids),
            "CaseList: sha256이 case_ids와 맞지 않음",
        )
        _require(
            [c.get("task_id") for c in self.cases] == list(self.case_ids),
            "CaseList: cases 순서가 case_ids와 다름",
        )

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> CaseList:
        return cls(**_strict_fields(cls, data, "CaseList"))

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


# ---------------------------------------------------------------- 조건 C·예측·판정


@dataclass(frozen=True)
class AdapterRecord:
    """C 어댑터 기록. 파일은 git 밖, 위치·해시·사례 해시·스텝별 손실은 이 기록(git 안)에."""

    adapter_id: str
    split_id: str
    kind: str
    lora_seed: int
    model: str
    model_revision: str
    case_list_hash: str
    location: str
    sha256: str
    losses: list[float]
    steps: int
    status: str

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> AdapterRecord:
        return cls(**_strict_fields(cls, data, "AdapterRecord"))

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True)
class Prediction:
    """조건 하나의 과제 하나에 대한 답. 형식 오류도 지우지 않고 format_error=True로 남긴다."""

    task_id: str
    condition: str
    raw_text: str
    choice: str | None
    confidence: float | None
    format_error: bool
    context_case_hash: str | None = None
    adapter_id: str | None = None

    def __post_init__(self) -> None:
        _require(self.condition in CONDITIONS, f"Prediction: 모르는 조건 {self.condition}")
        if not self.format_error:
            _require(self.choice in CHOICES, f"Prediction {self.task_id}: choice 오류")

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> Prediction:
        return cls(**_strict_fields(cls, data, "Prediction"))

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True)
class Verdict:
    """판정 결과(FR6.2). 문턱 숫자는 `rsi.evaluate.verdict`의 동결 상수만 쓴다."""

    label: str
    c_minus_b: float
    ci_low: float
    ci_high: float
    c_minus_b1_ci_low: float
    c_minus_b2_ci_low: float

    def __post_init__(self) -> None:
        _require(self.label in VERDICT_LABELS, f"Verdict: 모르는 판정 {self.label}")

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)
