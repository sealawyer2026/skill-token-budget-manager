---
name: token-budget-manager
description: Token budget management tool with spending tracking, alerts, and reports. Set monthly budgets, record usage, get alerts at 50/80/100%, and generate daily/weekly/monthly reports.
---

# Token预算管家

帮助用户设定预算、追踪消费、预警超支的Token管理工具。

## 功能

- ✅ 月度预算设定
- ✅ Token使用记录
- ✅ 三级预警 (50%/80%/100%)
- ✅ 日报/周报/月报
- ✅ 多项目管理

## 使用

```bash
# 设置预算
python main.py set --amount 1000

# 记录使用
python main.py record --model gpt-4o --input-tokens 2000 --cost 0.05

# 查看状态
python main.py status

# 生成报告
python main.py report --period weekly
```

## 预警规则

- 💡 50% - 使用过半提醒
- ⚠️ 80% - 危险警告
- 🚨 100% - 超支警报
