Show a quick status overview of all active clients and projects.

Steps:
1. Read all files in `ops/clients/`.
2. Read all files in `ops/projects/`.
3. Read the latest file in `ops/finance/` (by filename date).
4. Output a compact dashboard:

---

# 状态总览 — [当前日期]

## 活跃客户 ([count])
| 客户 | 服务内容 | 进行中项目数 |
|------|----------|------------|

## 进行中项目 ([count])
| 项目 | 客户 | 状态 | 下一步行动 |
|------|------|------|----------|

## 本月财务（快览）
- 收入：
- 支出：
- 净收入：

---

If `ops/` directories are empty, output: "暂无数据，使用 /new-client 开始录入。"
