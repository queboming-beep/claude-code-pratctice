Generate a weekly work report.

Steps:
1. Read all files under `ops/projects/` to get project statuses.
2. Read all files under `ops/clients/` to get active client list.
3. Identify all projects with status "进行中" (in progress).
4. Summarize: what was accomplished this week, what is pending, what needs attention.
5. Output a clean weekly report in this format:

---

# 本周工作报告 — [当前日期]

## 本周完成
- [列出本周完成的里程碑或交付]

## 进行中的项目
| 项目 | 客户 | 状态 | 下一步 |
|------|------|------|--------|

## 需关注的问题
- [任何阻塞项或风险]

## 下周计划
- [下周优先事项]

---

Keep the report concise and actionable.
