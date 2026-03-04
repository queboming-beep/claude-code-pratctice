# 一人公司 AI 运营体系

基于 Claude / Claude Code 构建的**一人公司自动化运营基础设施**。适用于 AI 驱动的服务业务，核心目标：用 AI 放大个人杠杆，让一个人具备团队的交付能力。

---

## 公司架构理念

```
┌─────────────────────────────────────┐
│         战略层（你来决策）             │  客户关系、定价、产品方向
├─────────────────────────────────────┤
│         交付层（AI 生成 + 你审核）     │  分析报告、服务内容、提案
├─────────────────────────────────────┤
│         运营层（AI 全自动）           │  任务调度、数据处理、汇总
└─────────────────────────────────────┘
```

**核心原则**：
- 你只做 AI 无法替代的事：建立信任、判断方向、最终决策
- 所有重复性工作，用 prompt + 脚本封装，一键执行
- 输入标准化 → AI 处理 → 你审核 → 交付客户

---

## 仓库结构

```
.
├── .claude/
│   ├── CLAUDE.md              # Claude Code 公司上下文（必读）
│   └── commands/              # 自定义斜杠命令
│       ├── new-client.md      # /new-client
│       ├── weekly-report.md   # /weekly-report
│       └── status.md          # /status
├── ops/
│   ├── clients/               # 客户档案
│   ├── projects/              # 项目跟踪
│   └── finance/               # 财务记录
├── workflows/
│   ├── report_generator.py    # 自动生成分析报告
│   ├── data_processor.py      # 批量数据处理
│   └── task_scheduler.py      # 定时任务调度
├── prompts/
│   ├── client_proposal.md     # 客户提案模板
│   ├── analysis_report.md     # 分析报告模板
│   └── service_delivery.md    # 服务交付模板
└── requirements.txt
```

---

## 快速开始

### 1. 安装依赖

```bash
pip install -r requirements.txt
```

### 2. 配置环境变量

```bash
export ANTHROPIC_API_KEY="your-api-key-here"
```

### 3. 使用 Claude Code（日常操作）

在仓库目录启动 Claude Code：

```bash
claude
```

Claude 会自动加载 `.claude/CLAUDE.md`，了解你的公司背景。

**常用命令**：

```
/new-client 客户名称        # 创建新客户档案
/weekly-report              # 生成本周工作报告
/status                     # 查看所有项目状态
```

### 4. 运行自动化工作流

```bash
# 生成客户分析报告
python workflows/report_generator.py --client 客户名称

# 批量处理数据文件
python workflows/data_processor.py --input data/raw.csv

# 启动定时任务调度器
python workflows/task_scheduler.py
```

---

## Claude Agent 使用策略

### Claude Code 作为"虚拟员工"

- `.claude/CLAUDE.md` 是 Claude 的"入职手册"，描述公司背景、服务内容、工作规范
- 自定义命令（`commands/`）封装高频操作，避免重复输入
- 直接让 Claude 操作 `ops/` 目录下的文件，管理客户和项目

### Claude API 作为"自动化引擎"

- `workflows/` 下的脚本调用 Claude API 处理批量任务
- 使用结构化输出（JSON）便于程序处理结果
- 所有 API 调用记录日志，方便审查和追溯

### Prompt 模板库

`prompts/` 目录是你的核心资产：
- 经过验证的高质量 prompt，直接复用
- 包含角色设定、输入格式、输出格式要求
- 持续迭代优化，形成竞争壁垒

---

## 日常工作流

```
每天开始
  └─ /status                    # 了解今日待办

接到新客户
  └─ /new-client 客户名          # 建立客户档案

项目执行中
  └─ 直接在 ops/projects/ 更新   # Claude 读取并辅助

每周结束
  └─ /weekly-report             # 汇总本周成果
  └─ python workflows/report_generator.py  # 生成交付报告
```
