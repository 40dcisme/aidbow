# -*- coding: utf-8 -*-
"""aidbow_gstl 单测：阶段机 + 实例读写 + 心跳 + append。"""
import json
import os
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from aidbow_gstl import GSTL, PHASES, PHASE_LABEL  # noqa: E402


def setup():
    tmp = tempfile.mkdtemp(prefix="gstl-test-")
    g = GSTL(tmp)
    # 建一个实例
    g.instances.joinpath("demo").mkdir()
    g.instances.joinpath("demo", "config.json").write_text(
        json.dumps({"name": "demo", "owner": "A-001", "phase": "goal"}), encoding="utf-8")
    g.instances.joinpath("demo", "goal.md").write_text("# GOAL demo", encoding="utf-8")
    return g


def test_phases_order():
    assert PHASES == ["goal", "status", "gap", "strategy", "task", "exec", "retro", "loop"]
    assert len(PHASE_LABEL) == len(PHASES)


def test_list_and_heartbeat():
    g = setup()
    assert g.list_instances() == ["demo"]
    hb = g.heartbeat()
    assert len(hb) == 1
    assert hb[0]["phase"] == "goal"
    assert hb[0]["goal"] == "# GOAL demo"
    assert hb[0]["owner"] == "A-001"


def test_next_phase():
    g = setup()
    assert g.next_phase("demo") == "status"
    assert g.next_phase("demo") == "gap"
    assert g.next_phase("demo") == "strategy"
    assert g.load("demo")["phase"] == "strategy"


def test_set_phase_loop_back():
    g = setup()
    # 走完整个 LOOP
    for _ in range(len(PHASES)):
        g.next_phase("demo")
    assert g.load("demo")["phase"] == "loop"  # 停在 loop（监控官反馈后手动回 goal）
    assert g.set_phase("demo", "goal")
    assert g.load("demo")["phase"] == "goal"
    assert not g.set_phase("demo", "bogus")


def test_update_file_and_append():
    g = setup()
    assert g.update_file("demo", "strategy.md", "# Strategy", "策略确立")
    assert "Strategy" in g.load("demo")["strategy"]
    assert g.append("demo", "retro.md", "首轮回顾")
    assert "首轮回顾" in g.load("demo")["retro"]
    # 非法文件拒绝
    assert not g.update_file("demo", "evil.py", "x")
    assert not g.append("demo", "secret.txt", "x")


def test_missing_instance():
    g = setup()
    assert g.load("nope") is None


def _run():
    tests = [v for k, v in sorted(globals().items()) if k.startswith("test_")]
    passed = 0
    for t in tests:
        try:
            t()
            passed += 1
            print(f"  ✅ {t.__name__}")
        except AssertionError as e:
            print(f"  ❌ {t.__name__}: {e}")
    print(f"\n{passed}/{len(tests)} passed")
    sys.exit(0 if passed == len(tests) else 1)


if __name__ == "__main__":
    _run()
