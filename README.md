# Token预算管家

[![Version](https://img.shields.io/badge/version-1.0.0-blue.svg)](https://github.com/sealawyer2026/skill-token-budget-manager)

> Token Budget Manager - 帮你管理AI消费预算

## 🎯 简介

Token预算管家是一款Token消费管理工具，帮助用户设定预算、追踪消费、预警超支，让AI使用成本可控。

## ✨ 功能特性

- 💰 **预算设定** - 设置月度消费上限
- 📝 **使用记录** - 记录每次API调用
- 🚨 **智能预警** - 50%/80%/100%三级预警
- 📊 **消费报告** - 日报/周报/月报
- 📁 **多项目管理** - 支持多个项目独立预算

## 🚀 快速开始

```bash
# 安装
pip install -r requirements.txt

# 设置月度预算
python main.py set --amount 1000 --currency CNY

# 记录使用
python main.py record --model gpt-4o --input-tokens 2000 --cost 0.05

# 查看预算状态
python main.py status

# 生成周报
python main.py report --period weekly
```

## 💡 使用示例

### 设置预算

```bash
$ python main.py set --amount 500 --currency CNY

✅ 预算设置成功
   月度限额: 500 CNY
   设置时间: 2026-03-28T09:15:00
```

### 记录使用

```bash
$ python main.py record --model gpt-4o --input-tokens 2000 --cost 0.05

✅ 使用记录已保存
   模型: gpt-4o
   Token: 2000 → 1000
   成本: 0.05 CNY
```

### 查看状态

```bash
$ python main.py status

📊 预算状态 (default)
   ✅ 预算充足，已使用 12.5%

   💰 月度预算: 1000 CNY
   📈 已使用: 125.00 (12.5%)
   💵 剩余: 875.00

   📝 Token消耗:
      输入: 50,000
      输出: 25,000
      总计: 75,000
```

### 预警提示

```bash
$ python main.py check

⚠️ 预算即将用完！已使用 85.3%
   当前使用: 853.00
   预算上限: 1000.00
   使用比例: 85.30%
```

## 📊 预警规则

| 使用比例 | 级别 | 图标 | 提示 |
|----------|------|------|------|
| < 50% | 正常 | ✅ | 预算充足 |
| ≥ 50% | 警告 | 💡 | 使用过半 |
| ≥ 80% | 危险 | ⚠️ | 即将用完 |
| ≥ 100% | 超支 | 🚨 | 已超支 |

## 📁 项目结构

```
skill-token-budget-manager/
├── main.py              # CLI入口
├── budget_manager.py    # 预算管理核心
├── config.json          # 配置文件
├── tests/               # 测试套件
├── SKILL.md             # 技能文档
└── README.md            # 使用说明
```

## 🔧 配置

编辑 `config.json`:

```json
{
  "alert_thresholds": {
    "warning": 0.5,   // 50%预警
    "danger": 0.8,    // 80%预警
    "critical": 1.0   // 100%预警
  }
}
```

## 📄 License

MIT License
