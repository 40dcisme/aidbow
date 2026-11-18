# aidbow-gstl

**GSTL · Goal-Strategy-Task-Loop 目标推进循环引擎**（Aidbow Creative OS 模块，MIT 开源）

Agent 定期开会追项目是否达到 GOAL，按当前状态制定 Strategy 与子项 Task，
推进一轮，再在大节点回顾是否更接近 GOAL——循环直到达标。

## 核心概念

```
G(Goal定锚) → S(Status采集) → A(Gap审核) → S(Strategy会议) → T(Task分解)
→ Exec(执行) → R(Retro回顾) → L(Loop反馈) → 回到 S
```

- **G 主执行人**：定可量化 GOAL、拍板、对结果负责
- **S 状态跟踪员**：采集真实状态（不编造）
- **A GAP 审核员**：对照 GOAL 找差距（量化缺口）
- **S 策略主理人**：开会确立 Strategy（求新求变，摒弃无效）
- **T 任务主理人**：Strategy → Task 分解分派
- **R 回顾主理人**：大节点回顾接近度
- **L 监控官**：流程反馈、优化下一轮规则

每个实例在 `config.json` 配置各环节主理人（Agent ID），各司其职、专精提交。
透明留底（全部写入实例目录 + 可选 git 提交），接受批评监督。

## 用法

```python
from aidbow_gstl import GSTL

g = GSTL("/path/to/instances", repo="/path/to/git/repo")  # repo 可选（透明留底）
g.list_instances()          # ['baokr-revenue']
g.heartbeat()               # [{name, phase, phase_label, goal, owner, updated}]
g.next_phase("baokr-revenue")   # goal → status
g.set_phase("baokr-revenue", "strategy")
g.update_file("baokr-revenue", "strategy.md", "# Strategy ...", "策略确立")
g.append("baokr-revenue", "retro.md", "首轮回顾")
```

## 实例目录结构

```
instances/<name>/
├── config.json      # 主理人配置 + 当前阶段
├── goal.md          # GOAL（SMART）
├── status.md        # 当前状态（每轮更新）
├── gap.md           # GAP 分析（每轮更新）
├── strategy.md      # 本轮 Strategy
├── tasks.md         # Task 列表（含状态）
├── retro.md         # 回顾记录（append）
├── feedback.md      # 监控官反馈（append）
└── log.md           # 透明留底日志（append）
```

## 部署参考

- **可视化平台**：gstl.aidbow.com（纯 stdlib 服务，令牌写接口 + git 留底）
- **CRON 调度**：每日心跳（阶段检查 → 主理人提醒 → 卡住报警）

## 测试

```bash
python3 tests/test_gstl.py     # 6/6：阶段机/读写/心跳/append/非法拒绝
```
