#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Token预算管家 - CLI入口
Token Budget Manager CLI

帮助用户设定预算、追踪消费、预警超支
"""

import argparse
import json
import sys
from datetime import datetime

from budget_manager import TokenBudgetManager, get_manager, AlertLevel


def print_header():
    """打印标题"""
    print("""
╔══════════════════════════════════════════════╗
║     Token预算管家 v1.0.0                     ║
║     Token Budget Manager                     ║
╚══════════════════════════════════════════════╝
""")


def cmd_set_budget(args):
    """设置预算"""
    manager = get_manager(args.data_dir)
    
    budget = manager.set_budget(
        monthly_limit=args.amount,
        currency=args.currency,
        project=args.project
    )
    
    print(f"✅ 预算设置成功")
    print(f"   月度限额: {budget.monthly_limit} {budget.currency}")
    if budget.project_name:
        print(f"   项目名称: {budget.project_name}")
    print(f"   设置时间: {budget.created_at}")


def cmd_record(args):
    """记录使用"""
    manager = get_manager(args.data_dir)
    
    record = manager.record_usage(
        model=args.model,
        input_tokens=args.input_tokens,
        output_tokens=args.output_tokens or (args.input_tokens // 2),
        cost=args.cost,
        currency=args.currency,
        task_type=args.task,
        project=args.project
    )
    
    print(f"✅ 使用记录已保存")
    print(f"   模型: {record.model}")
    print(f"   Token: {record.input_tokens} → {record.output_tokens}")
    print(f"   成本: {record.cost} {record.currency}")
    
    # 检查预警
    alert = manager.check_alert(args.project)
    if alert and alert.level != AlertLevel.NORMAL:
        print(f"\n{alert.message}")


def cmd_status(args):
    """查看状态"""
    manager = get_manager(args.data_dir)
    status = manager.get_budget_status(args.project)
    
    if "error" in status:
        print(f"❌ {status['error']}")
        print(f"   请先设置预算: python main.py set --amount 1000")
        return
    
    # 根据预警级别显示不同图标
    level_icons = {
        "normal": "✅",
        "warning": "💡",
        "danger": "⚠️",
        "critical": "🚨"
    }
    icon = level_icons.get(status['alert_level'], "✅")
    
    print(f"📊 预算状态 ({status['project']})")
    print(f"   {icon} {status['alert_message']}")
    print()
    print(f"   💰 月度预算: {status['budget_limit']} {status['currency']}")
    print(f"   📈 已使用: {status['current_usage']} ({status['usage_percentage']}%)")
    print(f"   💵 剩余: {status['remaining']}")
    print()
    print(f"   📝 Token消耗:")
    print(f"      输入: {status['total_input_tokens']:,}")
    print(f"      输出: {status['total_output_tokens']:,}")
    print(f"      总计: {status['total_input_tokens'] + status['total_output_tokens']:,}")
    
    if args.json:
        print(json.dumps(status, ensure_ascii=False, indent=2))


def cmd_report(args):
    """生成报告"""
    manager = get_manager(args.data_dir)
    report = manager.generate_report(
        period=args.period,
        project=args.project
    )
    
    print(f"📋 {report['title']}")
    print(f"   生成时间: {report['generated_at']}")
    print()
    
    summary = report['summary']
    print(f"💰 消费汇总:")
    print(f"   总成本: {summary['total_cost']}")
    print(f"   总调用: {summary['total_calls']} 次")
    print(f"   输入Token: {summary['total_input_tokens']:,}")
    print(f"   输出Token: {summary['total_output_tokens']:,}")
    print()
    
    if report['by_model']:
        print(f"🤖 按模型统计:")
        for model, stats in sorted(report['by_model'].items(), key=lambda x: x[1]['cost'], reverse=True):
            print(f"   {model}: {stats['cost']:.4f} ({stats['calls']}次, {stats['tokens']:,}tokens)")
        print()
    
    if report['by_task']:
        print(f"📂 按任务统计:")
        for task, stats in sorted(report['by_task'].items(), key=lambda x: x[1]['cost'], reverse=True):
            print(f"   {task}: {stats['cost']:.4f} ({stats['calls']}次)")
    
    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=2))


def cmd_check(args):
    """检查预警"""
    manager = get_manager(args.data_dir)
    alert = manager.check_alert(args.project)
    
    if not alert:
        print("❌ 未设置预算")
        return
    
    level_icons = {
        AlertLevel.NORMAL: "✅",
        AlertLevel.WARNING: "💡",
        AlertLevel.DANGER: "⚠️",
        AlertLevel.CRITICAL: "🚨"
    }
    icon = level_icons.get(alert.level, "✅")
    
    print(f"{icon} {alert.message}")
    print(f"   当前使用: {alert.current_usage:.4f}")
    print(f"   预算上限: {alert.budget_limit:.4f}")
    print(f"   使用比例: {alert.percentage*100:.2f}%")


def cmd_list(args):
    """列出所有预算"""
    manager = get_manager(args.data_dir)
    
    if not manager.budgets:
        print("📭 暂无预算设置")
        return
    
    print(f"📊 预算列表 ({len(manager.budgets)} 个):")
    print("-" * 60)
    print(f"{'项目':<20} {'月度预算':<15} {'已使用':<15} {'状态':<10}")
    print("-" * 60)
    
    for budget_id, budget in manager.budgets.items():
        usage, _, _ = manager.get_monthly_usage(project=budget.project_name)
        percentage = (usage / budget.monthly_limit * 100) if budget.monthly_limit > 0 else 0
        
        if percentage >= 100:
            status = "🚨 超支"
        elif percentage >= 80:
            status = "⚠️ 危险"
        elif percentage >= 50:
            status = "💡 警告"
        else:
            status = "✅ 正常"
        
        project_name = budget.project_name or "默认项目"
        print(f"{project_name:<20} {budget.monthly_limit} {budget.currency:<10} {usage:.2f} ({percentage:.1f}%) {status}")


def main():
    """主入口"""
    parser = argparse.ArgumentParser(
        description="Token预算管家 - 帮你管理AI消费预算",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例:
  # 设置月度预算
  python main.py set --amount 1000 --currency CNY
  
  # 记录一次API调用
  python main.py record --model gpt-4o --input-tokens 2000 --cost 0.05
  
  # 查看当前预算状态
  python main.py status
  
  # 生成周报
  python main.py report --period weekly
  
  # 检查预警
  python main.py check

预警规则:
  - 50%: 💡 警告提示
  - 80%: ⚠️ 危险警告
  - 100%: 🚨 超支警报
        """
    )
    
    parser.add_argument('--version', action='version', version='Token预算管家 v1.0.0')
    parser.add_argument('--data-dir', default='./data', help='数据存储目录')
    parser.add_argument('--project', help='项目名称')
    parser.add_argument('--json', action='store_true', help='输出JSON格式')
    
    subparsers = parser.add_subparsers(dest='command', help='可用命令')
    
    # set 命令 - 设置预算
    set_parser = subparsers.add_parser('set', help='设置月度预算')
    set_parser.add_argument('--amount', type=float, required=True, help='月度预算金额')
    set_parser.add_argument('--currency', default='CNY', choices=['CNY', 'USD'], help='货币')
    
    # record 命令 - 记录使用
    record_parser = subparsers.add_parser('record', help='记录Token使用')
    record_parser.add_argument('--model', required=True, help='模型名称')
    record_parser.add_argument('--input-tokens', type=int, required=True, help='输入token数')
    record_parser.add_argument('--output-tokens', type=int, help='输出token数')
    record_parser.add_argument('--cost', type=float, required=True, help='成本')
    record_parser.add_argument('--currency', default='CNY', help='货币')
    record_parser.add_argument('--task', help='任务类型')
    
    # status 命令 - 查看状态
    status_parser = subparsers.add_parser('status', help='查看预算状态')
    
    # report 命令 - 生成报告
    report_parser = subparsers.add_parser('report', help='生成消费报告')
    report_parser.add_argument('--period', default='daily', 
                              choices=['daily', 'weekly', 'monthly'],
                              help='报告周期')
    
    # check 命令 - 检查预警
    check_parser = subparsers.add_parser('check', help='检查预算预警')
    
    # list 命令 - 列出预算
    list_parser = subparsers.add_parser('list', help='列出所有预算')
    
    args = parser.parse_args()
    
    if not args.command:
        print_header()
        parser.print_help()
        sys.exit(0)
    
    try:
        if args.command == 'set':
            cmd_set_budget(args)
        elif args.command == 'record':
            cmd_record(args)
        elif args.command == 'status':
            cmd_status(args)
        elif args.command == 'report':
            cmd_report(args)
        elif args.command == 'check':
            cmd_check(args)
        elif args.command == 'list':
            cmd_list(args)
    except KeyboardInterrupt:
        print("\n\n操作已取消")
        sys.exit(0)
    except Exception as e:
        print(f"\n❌ 错误: {e}")
        sys.exit(1)


if __name__ == '__main__':
    main()
