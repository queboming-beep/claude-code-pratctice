# 一人公司 AI 运营体系 — 实施计划

## 目标

在此仓库中构建一套完整的、可复用的**一人公司 AI 运营基础设施**，核心围绕：
- AI 驱动的服务交付
- 业务流程自动化（报告、数据处理、任务调度）
- Claude / Claude Code 作为核心 agent 深度集成

---

## 一、公司架构理论框架

### 1.1 一人公司的核心原则

| 传统公司 | 一人公司 + AI |
|---------|-------------|
| 分工细化，人力堆砌 | 流程标准化，AI 放大杠杆 |
| 大量内部会议沟通 | 异步工作，文档驱动 |
| 固定成本高（人员） | 边际成本接近零（API 调用） |
| 决策链长 | 决策即刻执行 |

### 1.2 业务层次分离（关键架构原则）

```
┌─────────────────────────────────────┐
│         战略层（你来做）              │  客户关系、定价、产品方向
├─────────────────────────────────────┤
│         交付层（AI + 你审核）         │  内容生成、数据分析、报告
├─────────────────────────────────────┤
│         运营层（AI 自动化）           │  任务调度、数据处理、通知
└─────────────────────────────────────┘
```

---

## 二、仓库结构设计

```
claude-code-pratctice/
├── .claude/
│   ├── CLAUDE.md                  # Claude Code 上下文 & 指令
│   └── commands/                  # 自定义斜杠命令
│       ├── new-client.md          # /new-client 快速录入客户
│       ├── weekly-report.md       # /weekly-report 生成周报
│       └── status.md              # /status 项目状态汇总
├── ops/                           # 业务运营数据
│   ├── clients/                   # 客户档案（Markdown）
│   ├── projects/                  # 项目跟踪
│   └── finance/                   # 收入/支出记录
├── workflows/                     # 自动化工作流脚本
│   ├── report_generator.py        # 报告自动生成
│   ├── data_processor.py          # 数据处理 pipeline
│   └── task_scheduler.py          # 任务调度器
├── prompts/                       # 可复用 Prompt 库
│   ├── client_proposal.md         # 客户提案模板
│   ├── analysis_report.md         # 分析报告模板
│   └── service_delivery.md        # 服务交付模板
├── README.md                      # 更新为完整说明文档
└── requirements.txt               # Python 依赖
```

---

## 三、实施步骤

### Step 1: CLAUDE.md — 给 Claude 的"公司操作手册"
让 Claude Code 知道公司背景、服务内容、工作规范，避免每次重复说明。

### Step 2: 自定义斜杠命令（/commands）
常用动作一键触发：
- `/new-client` → 录入新客户，自动建档
- `/weekly-report` → 扫描本周项目进展，生成周报
- `/status` → 汇总所有项目状态

### Step 3: 业务运营目录（ops/）
用结构化 Markdown 管理客户、项目、财务，Claude 可直接读取并操作。

### Step 4: 自动化工作流（workflows/）
Python 脚本 + Claude API：
- `report_generator.py`：读取数据 → 调用 Claude → 输出格式化报告
- `data_processor.py`：处理输入数据，Claude 做分析和摘要
- `task_scheduler.py`：定时任务，自动触发上述流程

### Step 5: Prompt 模板库（prompts/）
沉淀高质量 prompt，形成可复用资产，是一人公司的核心竞争力。

---

## 四、Claude Agent 高效使用策略

### 4.1 Claude Code 作为"虚拟员工"
- 在 CLAUDE.md 中写明业务背景、常用工具、工作规范
- 用自定义命令替代重复性指令
- 让 Claude Code 直接操作文件（客户档案、项目记录）

### 4.2 Claude API 作为"自动化引擎"
- 批量处理：数据 → Claude → 报告/结论
- 定时触发：无需人工干预的 pipeline
- 结构化输出：JSON 格式输出便于程序处理

### 4.3 工作流设计原则
- **输入标准化**：所有数据有固定格式，Claude 才能稳定处理
- **输出可审查**：AI 生成 → 你审核 → 交付客户
- **错误可追溯**：日志记录每次 AI 调用的输入/输出

---

## 五、文件清单（需创建）

1. `README.md` — 更新为完整的仓库说明
2. `.claude/CLAUDE.md` — Claude Code 公司上下文
3. `.claude/commands/new-client.md` — 斜杠命令
4. `.claude/commands/weekly-report.md` — 斜杠命令
5. `.claude/commands/status.md` — 斜杠命令
6. `ops/clients/.gitkeep` — 目录占位
7. `ops/projects/.gitkeep` — 目录占位
8. `ops/finance/.gitkeep` — 目录占位
9. `workflows/report_generator.py` — 报告生成器
10. `workflows/data_processor.py` — 数据处理器
11. `workflows/task_scheduler.py` — 任务调度器
12. `prompts/client_proposal.md` — 提案模板
13. `prompts/analysis_report.md` — 分析报告模板
14. `prompts/service_delivery.md` — 服务交付模板
15. `requirements.txt` — Python 依赖
