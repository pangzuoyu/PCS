"""P4-0-1 calc_lineage 收口单测（fake session，无 DB）。

- finalize_calc_record 写 record_hash（16 hex）+ DataLineage 血缘
  （source→record，change_diff 含 formula_version）
- 6 位有效数字规范化：第 7 位有效数字变化 hash 不变
- RECORD_TYPE_REGISTRY 占位 4 类（裁决 #1）
"""
from __future__ import annotations

import re
import uuid

import pytest

from app.models.calc import PipingResult
from app.services.calc_lineage import (
    RECORD_TYPE_REGISTRY,
    finalize_calc_record,
)

_HASH_RE = re.compile(r"^[0-9a-f]{16}$")


class _FakeSession:
    """最小 AsyncSession 占位（仿 test_reversal_approval._FakeSession）。"""

    def __init__(self) -> None:
        self.added: list = []
        self.commits = 0

    def add(self, obj) -> None:
        """记录 add 调用（service 层用 self.added 断言）。"""
        self.added.append(obj)

    async def flush(self) -> None:
        return None

    async def commit(self) -> None:
        self.commits += 1


def _make_record(**overrides) -> PipingResult:
    """构造最小 PipingResult（fake session 无 DB 约束，只填 hash 相关字段）。

    pipe_id 显式给值：mapped_column(default) 在 flush 时才生效，fake session
    的 flush 是 no-op，PK 默认值不会被应用（真实 session 由 LineageTracker
    内部首笔 flush 落 PK）。
    """
    base = {
        "pipe_id": uuid.uuid4(),
        "seq_no": 1,
        "line_no": "L-001",
        "design_press": 1.2345671,
    }
    base.update(overrides)
    return PipingResult(**base)


# ============================================================================
# 1. RECORD_TYPE_REGISTRY 占位
# ============================================================================


def test_registry_contains_all_calc_record_types() -> None:
    """registry 覆盖 P5-0-1a + P5-0-5 + P5-0-2 + P5-1-4 + P5-2-4 + P6-1 + P6-2 +
    P6-3 + P5-0-1b T1 落地后的全部 21 类 record。

    P4-TASK0 5 类 + P5-0-1a 新增 3 类（ReliefResult / ColumnSizingResult / MixerResult）。
    Task 24 (P5-0-5) 扩展为 9 类（+ProjectCalculationStandardProfile）。
    Task 2 (P5-0-2) 扩展为 10 类（+HeatResult，修正 P4 遗漏，ADR-0027 决策 2）。
    Task P5-1-4 扩展为 11 类（+VesselResult，ADR-0032 V1.1 决策 6）。
    Task P5-2-4 扩展为 12 类（+SepEquipResult，SEP_EQUIP 旋风/丝网/重力）。
    Task P6-1-7 扩展为 14 类（+CvResult/+RestrictionResult，SPEC §3.2.1.6/§3.2.2.6 + DICT V3.3）。
    Task P6-2-18 扩展为 17 类（+FlareSystemResult/+CoolingTowerResult/+PsychroResult，
    SPEC §3.2.3/§3.2.4/§3.2.5 + PCS-DICT-005/007）。
    Task P6-3-30 扩展为 20 类（+OpenChannelResult/+FiltrationResult/+CostEstResult，
    SPEC §3.2.6/§3.2.7/§3.2.8）。
    Task P5-0-1b T1 扩展为 21 类（+ThermosiphonCirculationResult，SUP-010 §3.5）。
    P10-H · T2（TODO-195）扩展为 22 类（+PmsItem —— PMS 管道材料规格，
    继承 RecordMixin ⇒ ⇒ 吃通用 9 态工作流）。
    批 2 Task 10（TODO-307 M8）扩展为 23 类（+PsvResult —— PSV 选型结果；
    8 个来源模块里唯一此前没登记的 ⇒ ⇒ ⇒ 缺它 ⇒ ⇒ ⇒ `change-impact`
    的 `_load_record` 按类名找不到模型 ⇒ ⇒ ⇒ PSV 记录进不去）。
    BEDD 导入批扩展为 24 类（+BeddRevision —— BEDD / BOD 版本审批）。
    COMMON 热值保存批扩展为 25 类（+HeatingValueResult —— 气体热值结果保存）。
    公用工程校审批扩展为 27 类（+UtilityHeatExchange / +UtilityEnergySummary）。
    PSV 批 A 扩展为 32 类（+BreathingValveResult / +Api2000NormalVentingResult /
    +Api2000WettedAreaResult / +Api2000EmergencyResult / +As1210OverpressureResult）。
    PIPE 批 B 扩展为 44 类（+12 张管道扩展计算结果表）。
    批 C 扩展为 50 类（+6 张结果表）。
    """
    assert set(RECORD_TYPE_REGISTRY) == {
        "PipingResult",
        "PumpResult",
        "FlashResult",
        "PipeNetworkResult",
        "TwoPhaseResult",
        # P5-0-1a 新增（2026-09-16）
        "ReliefResult",
        "ColumnSizingResult",
        "MixerResult",
        # P5-0-5 Task 24 新增（2026-09-16）
        "ProjectCalculationStandardProfile",
        # P5-0-2 Task 2 新增（2026-09-17，ADR-0027 决策 2）
        "HeatResult",
        # P5-1-4 新增（2026-09-17，ADR-0032 V1.1 决策 6）
        "VesselResult",
        # P5-2-4 新增（2026-09-17，SEP_EQUIP 旋风/丝网/重力/叶片/纤维）
        "SepEquipResult",
        # P6-1 Task 7 新增（2026-09-19，SPEC §3.2.1.6/§3.2.2.6 + DICT V3.3）
        "CvResult",
        "RestrictionResult",
        # P6-2 Task 18 新增（2026-09-24，SPEC §3.2.3/§3.2.4/§3.2.5 + PCS-DICT-005/007）
        "FlareSystemResult",
        "CoolingTowerResult",
        "PsychroResult",
        # P6-3 Task 30 新增（2026-09-25，SPEC §3.2.6/§3.2.7/§3.2.8）
        "OpenChannelResult",
        "FiltrationResult",
        "CostEstResult",
        # P5-0-1b T1 新增（2026-09-30，SUP-010 §3.5 热虹吸循环安装高度）
        "ThermosiphonCirculationResult",
        # P10-H · T2 新增（2026-11-23，TODO-195）：PMS 管道材料规格
        "PmsItem",
        # 批 2 Task 10 新增（2026-12-18，TODO-307 M8）：PSV 选型结果
        "PsvResult",
        # BEDD 导入批新增：BEDD / BOD 版本审批
        "BeddRevision",
        # COMMON 热值保存批新增：气体热值结果保存
        "HeatingValueResult",
        "UtilityHeatExchange",
        "UtilityEnergySummary",
        # PSV 批 A 新增（2026-12-30）
        "BreathingValveResult",
        "Api2000NormalVentingResult",
        "Api2000WettedAreaResult",
        "Api2000EmergencyResult",
        "As1210OverpressureResult",
        # PIPE 批 B 新增（2026-12-30）：12 张管道扩展计算结果表
        "LineSizingResult",
        "LinkedLineSizingResult",
        "EatonHoldupResult",
        "CunliffeSlugCatcherResult",
        "Api14eErosionResult",
        "Api14ePressureDropResult",
        "SalamaVenkateshErosionResult",
        "Api14ePipeSizeResult",
        "Api14ePipeChainResult",
        "BeggsBrillHoldupResult",
        "WallThicknessSeamlessResult",
        "WallThicknessWeldedResult",
        # 批 C 新增（2026-12-30）：其余五模块 6 张结果表
        "SurgePressureResult",
        "ThreePhaseSeparatorResult",
        "As2360LimitResult",
        "As2360SizingResult",
        "RestrictionHemResult",
        "TowerCurveResult",
    }


# ============================================================================
# 2. finalize_calc_record：record_hash + 血缘
# ============================================================================


@pytest.mark.asyncio
async def test_finalize_writes_record_hash_and_lineage() -> None:
    """record_hash 非空 16 hex；每个 source stream 一条血缘，含 formula_version。"""
    db = _FakeSession()
    rec = _make_record()
    sids = [uuid.uuid4(), uuid.uuid4()]
    await finalize_calc_record(
        db, rec, source_stream_ids=sids, formula_version="Fv1.0"
    )
    assert _HASH_RE.match(rec.record_hash), f"hash 非 16 hex: {rec.record_hash}"
    assert len(db.added) == len(sids)
    # 精确比对：每条血缘 → 对应一个 source stream + record 主键
    paired = sorted(db.added, key=lambda x: x.source_ref_id)
    expected = sorted(sids)
    for ln, sid in zip(paired, expected, strict=True):
        assert ln.record_type == "PipingResult"
        assert ln.source_ref_type == "Stream"
        assert ln.source_ref_id == sid
        assert ln.record_id == rec.pipe_id
        diff = ln.change_diff_json
        assert diff["formula_version"] == "Fv1.0"
        assert diff["record_hash"] == rec.record_hash
        assert isinstance(diff["hash"], str) and diff["hash"]
    # 事务由调用方控制：本函数不 commit
    assert db.commits == 0


@pytest.mark.asyncio
async def test_finalize_idempotent_same_hash() -> None:
    """同 record finalize 两次 → hash 相同（Finding 1 Important：幂等性）。

    第二次调用前不重置 record_hash（业务场景：重复收口/重放），hash 必须稳定。
    """
    db1 = _FakeSession()
    rec1 = _make_record()
    await finalize_calc_record(
        db1, rec1, source_stream_ids=[uuid.uuid4()], formula_version="v"
    )
    db2 = _FakeSession()
    rec2 = _make_record()
    await finalize_calc_record(
        db2, rec2, source_stream_ids=[uuid.uuid4()], formula_version="v"
    )
    # 业务重放场景：第二次 finalize 前 record_hash 已被上一次写入
    rec1.record_hash = "stale-from-prior-finalize"  # noqa: S105
    await finalize_calc_record(
        db1, rec1, source_stream_ids=[uuid.uuid4()], formula_version="v"
    )
    assert rec1.record_hash == rec2.record_hash


@pytest.mark.asyncio
async def test_hash_deterministic_same_input() -> None:
    """同输入 → hash 确定（两次独立构造）。"""
    hashes = []
    for _ in range(2):
        db = _FakeSession()
        rec = _make_record()
        await finalize_calc_record(
            db, rec, source_stream_ids=[uuid.uuid4()], formula_version="v"
        )
        hashes.append(rec.record_hash)
    assert hashes[0] == hashes[1]


@pytest.mark.asyncio
async def test_hash_stable_at_7th_significant_digit() -> None:
    """数值第 7 位有效数字变化 → 6 位规范化 → hash 不变；第 6 位变化 → hash 变。"""
    base = _make_record(design_press=1.2345671)
    db = _FakeSession()
    await finalize_calc_record(
        db, base, source_stream_ids=[uuid.uuid4()], formula_version="v"
    )

    bump7 = _make_record(design_press=1.2345679)  # 第 7 位有效数字 7→9
    db7 = _FakeSession()
    await finalize_calc_record(
        db7, bump7, source_stream_ids=[uuid.uuid4()], formula_version="v"
    )
    assert bump7.record_hash == base.record_hash

    bump6 = _make_record(design_press=1.2345771)  # 第 6 位有效数字 6→7
    db6 = _FakeSession()
    await finalize_calc_record(
        db6, bump6, source_stream_ids=[uuid.uuid4()], formula_version="v"
    )
    assert bump6.record_hash != base.record_hash

    bump1 = _make_record(design_press=2.2345671)  # 第 1 位有效数字 1→2
    db1 = _FakeSession()
    await finalize_calc_record(
        db1, bump1, source_stream_ids=[uuid.uuid4()], formula_version="v"
    )
    assert bump1.record_hash != base.record_hash


# ============================================================================
# 6. TODO-048：缺 `record_hash` 列的模型 ⇒ **带类型名**的明确异常
# ============================================================================


class TestFinalizeRejectsModelsWithoutRecordHash:
    """TODO-048 ①：`finalize_calc_record` 开头有**显式校验**（不是鸭子类型）。

    ⚠️ **为什么必须有**：原实现靠鸭子类型（`record.record_hash = ...`）
    ⇒ ⇒ ⇒ 缺列时抛裸 `AttributeError` ⇒ ⇒ ⇒ 读报错的人猜不到
    「这个模型不支持收口」⇒ ⇒ ⇒ 当年**靠一条注释**挡着 ⇒ ⇒ ⇒ 防线是注释不是代码。
    """

    async def test_raises_type_error_naming_the_model(self):
        """缺列 ⇒ `TypeError` 且**带上模型名**（不是裸 `AttributeError`）。"""
        from app.services.calc_lineage import finalize_calc_record

        class _NoHashRecord:
            """没有 `record_hash` 列的模型替身。"""

        with pytest.raises(TypeError) as exc:
            await finalize_calc_record(
                _FakeSession(),
                _NoHashRecord(),
                source_stream_ids=[],
                formula_version="v1",
            )

        assert "_NoHashRecord" in str(exc.value)
        assert "record_hash" in str(exc.value)

    async def test_registry_is_a_name_to_class_mapping_only(self):
        """⚠️ 注册表只是「**record_type 字符串 → ORM 类**」，**不是** finalize 支持清单。

        ⇒ ⇒ ⇒ 这条测试把它的**形状**钉住（**值都是 ORM 类** · 键是「名字」）
        ⇒ ⇒ ⇒ 免得有人后来把它当成「支持清单」往里加类型。

        ⚠️ **「键 == 类名」现在是成立的不变式**（TODO-055 · 2026-12-12 修完）
        ⇒ ⇒ ⇒ ⇒ 那条不变式由 `tests/api/v1/test_record_type_vocabulary.py` 与
        ⇒ ⇒ ⇒ ⇒ `scripts/check_vocab_consistency.py`（C2）钉住
        ⇒ ⇒ ⇒ ⇒ **不在这里重复断**（同一件事断两遍 ⇒ 两处漂移）。
        """
        assert RECORD_TYPE_REGISTRY["PipingResult"] is PipingResult
        for name, cls in RECORD_TYPE_REGISTRY.items():
            assert isinstance(cls, type), f"注册表 {name} 的值不是类：{cls!r}"
            assert hasattr(cls, "__table__"), f"注册表 {name} 的值不是 ORM 模型：{cls!r}"
