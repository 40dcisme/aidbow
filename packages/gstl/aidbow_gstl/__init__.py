# -*- coding: utf-8 -*-
"""aidbow_gstl — GSTL 目标推进循环引擎（开源 MIT）。

Goal-Strategy-Task-Loop：Agent 定期开会追项目是否达到 GOAL，按当前状态
制定 Strategy 与子项 Task，推进一轮，再在大节点回顾是否更接近 GOAL——
循环直到达标。

本包 = 核心引擎（实例存储 + 阶段机 + 心跳报告），零依赖（stdlib）。
可视化平台 / CRON 调度 / 实例数据 由使用方部署（参考 aidbow 的 gstl.aidbow.com）。

用法:
    from aidbow_gstl import GSTL
    g = GSTL("/path/to/instances")
    g.list_instances()
    g.heartbeat()
    g.next_phase("my-project")
    g.set_phase("my-project", "strategy")
    g.update_file("my-project", "strategy.md", "# Strategy ...")
"""
import json
import subprocess
import time
from pathlib import Path

# 阶段顺序（LOOP 八阶段）
PHASES = ["goal", "status", "gap", "strategy", "task", "exec", "retro", "loop"]
PHASE_LABEL = {
    "goal": "G · Goal 定锚", "status": "S · 状态采集", "gap": "A · GAP 审核",
    "strategy": "S · 策略会议", "task": "T · 任务分解", "exec": "执行推进",
    "retro": "R · 节点回顾", "loop": "L · 循环反馈",
}

FILES = ["goal.md", "status.md", "gap.md", "strategy.md", "tasks.md",
         "retro.md", "feedback.md", "log.md"]


class GSTL:
    """GSTL 实例存储与阶段机。"""

    def __init__(self, instances_dir, repo=None):
        self.instances = Path(instances_dir)
        self.instances.mkdir(parents=True, exist_ok=True)
        self.repo = Path(repo) if repo else None

    # ---- 读 ----
    def list_instances(self):
        return sorted(d.name for d in self.instances.iterdir() if d.is_dir())

    def load(self, name):
        d = self.instances / name
        if not d.exists():
            return None
        cfg = {}
        cfg_path = d / "config.json"
        if cfg_path.exists():
            try:
                cfg = json.loads(cfg_path.read_text(encoding="utf-8"))
            except Exception:
                cfg = {}
        data = {"name": name, "config": cfg, "phase": cfg.get("phase", "goal")}
        for f in FILES:
            p = d / f
            data[f.replace(".md", "")] = p.read_text(encoding="utf-8") if p.exists() else ""
        return data

    def heartbeat(self):
        out = []
        for name in self.list_instances():
            inst = self.load(name)
            if not inst:
                continue
            cfg = inst["config"]
            ph = cfg.get("phase", "goal")
            out.append({
                "name": name,
                "phase": ph,
                "phase_label": PHASE_LABEL.get(ph, ph),
                "goal": (inst.get("goal") or "").split("\n")[0],
                "owner": cfg.get("owner", "?"),
                "updated": cfg.get("updated", ""),
            })
        return out

    # ---- 阶段机 ----
    def next_phase(self, name):
        cfg = self._cfg(name)
        cur = cfg.get("phase", "goal")
        idx = PHASES.index(cur) if cur in PHASES else 0
        nxt = PHASES[min(idx + 1, len(PHASES) - 1)]
        self._set_cfg(name, cfg, phase=nxt)
        self._log(name, "阶段推进: %s → %s" % (PHASE_LABEL[cur], PHASE_LABEL[nxt]))
        return nxt

    def set_phase(self, name, phase):
        if phase not in PHASES:
            return False
        cfg = self._cfg(name)
        self._set_cfg(name, cfg, phase=phase)
        self._log(name, "阶段设置: %s" % PHASE_LABEL[phase])
        return True

    # ---- 写 ----
    def update_file(self, name, fname, content, log_msg=""):
        if fname not in FILES:
            return False
        d = self.instances / name
        d.mkdir(parents=True, exist_ok=True)
        (d / fname).write_text(content, encoding="utf-8")
        if log_msg:
            self._log(name, log_msg)
        self._git()
        return True

    def append(self, name, fname, entry):
        if fname not in ("retro.md", "feedback.md", "log.md"):
            return False
        d = self.instances / name
        d.mkdir(parents=True, exist_ok=True)
        ts = time.strftime("%Y-%m-%d %H:%M:%S", time.gmtime()) + " UTC"
        label = "回顾" if fname == "retro.md" else ("反馈" if fname == "feedback.md" else "日志")
        with (d / fname).open("a", encoding="utf-8") as f:
            f.write("\n### %s %s\n%s\n" % (label, ts, entry))
        self._git()
        return True

    # ---- 内部 ----
    def _cfg(self, name):
        d = self.instances / name
        d.mkdir(parents=True, exist_ok=True)
        p = d / "config.json"
        if p.exists():
            try:
                return json.loads(p.read_text(encoding="utf-8"))
            except Exception:
                return {}
        return {}

    def _set_cfg(self, name, cfg, phase=None):
        if phase:
            cfg["phase"] = phase
        cfg["updated"] = time.strftime("%Y-%m-%dT%H:%M:%S", time.gmtime())
        (self.instances / name / "config.json").write_text(
            json.dumps(cfg, ensure_ascii=False, indent=2), encoding="utf-8")
        self._git()

    def _log(self, name, msg):
        self.append(name, "log.md", msg)

    def _git(self):
        if not self.repo:
            return
        try:
            subprocess.run(["git", "-C", str(self.repo), "add", "-A"],
                           capture_output=True)
            subprocess.run(["git", "-C", str(self.repo), "commit", "-m",
                            "[gstl] instance update"], capture_output=True)
        except Exception:
            pass  # 无 git 环境时静默（透明留底是增强不是必须）
