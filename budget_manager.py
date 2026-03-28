#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Token预算管家 - 核心预算管理引擎
Token Budget Manager Core

帮助用户设定预算、追踪消费、预警超支
"""

import json
import os
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass, asdict
from enum import Enum
import threading


class AlertLevel(Enum):
    """预警级别"""
    NORMAL = "normal"      # 正常
    WARNING = "warning"    # 警告 (50%)
    DANGER = "danger"      # 危险 (80%)
    CRITICAL = "critical"  # 超支 (100%)


@dataclass
class Budget:
    """预算配置"""
    monthly_limit: float
    currency: str
    project_name: Optional[str] = None
    created_at: str = ""
    
    def __post_init__(self):
        if not self.created_at:
            self.created_at = datetime.now().isoformat()


@dataclass
class UsageRecord:
    """使用记录"""
    timestamp: str
    model: str
    input_tokens: int
    output_tokens: int
    cost: float
    currency: str
    task_type: Optional[str] = None
    project: Optional[str] = None


@dataclass
class Alert:
    """预警信息"""
    level: AlertLevel
    message: str
    current_usage: float
    budget_limit: float
    percentage: float
    timestamp: str


class TokenBudgetManager:
    """Token预算管家"""
    
    def __init__(self, data_dir: str = "./data"):
        """初始化"""
        self.data_dir = data_dir
        self.config = self._load_config()
        self.budgets: Dict[str, Budget] = {}
        self.usage_records: List[UsageRecord] = []
        self.lock = threading.Lock()
        
        os.makedirs(data_dir, exist_ok=True)
        self._load_data()
    
    def _load_config(self) -> Dict:
        """加载配置"""
        config_path = os.path.join(os.path.dirname(__file__), "config.json")
        try:
            with open(config_path, 'r', encoding='utf-8') as f:
                return json.load(f)
        except FileNotFoundError:
            return {
                "default_budget": {"monthly": 1000, "currency": "CNY"},
                "alert_thresholds": {"warning": 0.5, "danger": 0.8, "critical": 1.0}
            }
    
    def _load_data(self):
        """加载历史数据"""
        budget_file = os.path.join(self.data_dir, "budgets.json")
        usage_file = os.path.join(self.data_dir, "usage.json")
        
        try:
            with open(budget_file, 'r', encoding='utf-8') as f:
                budgets_data = json.load(f)
                self.budgets = {
                    k: Budget(**v) for k, v in budgets_data.items()
                }
        except FileNotFoundError:
            pass
        
        try:
            with open(usage_file, 'r', encoding='utf-8') as f:
                usage_data = json.load(f)
                self.usage_records = [UsageRecord(**r) for r in usage_data]
        except FileNotFoundError:
            pass
    
    def _save_data(self):
        """保存数据"""
        budget_file = os.path.join(self.data_dir, "budgets.json")
        usage_file = os.path.join(self.data_dir, "usage.json")
        
        with open(budget_file, 'w', encoding='utf-8') as f:
            json.dump({k: asdict(v) for k, v in self.budgets.items()}, f, ensure_ascii=False, indent=2)
        
        with open(usage_file, 'w', encoding='utf-8') as f:
            json.dump([asdict(r) for r in self.usage_records], f, ensure_ascii=False, indent=2)
    
    def set_budget(
        self, 
        monthly_limit: float, 
        currency: str = "CNY",
        project: Optional[str] = None
    ) -> Budget:
        """
        设置预算
        
        Args:
            monthly_limit: 月度预算上限
            currency: 货币 (CNY/USD)
            project: 项目名称 (可选)
        
        Returns:
            Budget对象
        """
        budget_id = project or "default"
        
        budget = Budget(
            monthly_limit=monthly_limit,
            currency=currency,
            project_name=project
        )
        
        with self.lock:
            self.budgets[budget_id] = budget
            self._save_data()
        
        return budget
    
    def record_usage(
        self,
        model: str,
        input_tokens: int,
        output_tokens: int,
        cost: float,
        currency: str,
        task_type: Optional[str] = None,
        project: Optional[str] = None
    ) -> UsageRecord:
        """
        记录Token使用
        
        Args:
            model: 模型名称
            input_tokens: 输入token数
            output_tokens: 输出token数
            cost: 成本
            currency: 货币
            task_type: 任务类型
            project: 项目名称
        
        Returns:
            UsageRecord对象
        """
        record = UsageRecord(
            timestamp=datetime.now().isoformat(),
            model=model,
            input_tokens=input_tokens,
            output_tokens=output_tokens,
            cost=cost,
            currency=currency,
            task_type=task_type,
            project=project
        )
        
        with self.lock:
            self.usage_records.append(record)
            # 只保留最近90天的记录
            cutoff = datetime.now() - timedelta(days=90)
            self.usage_records = [
                r for r in self.usage_records 
                if datetime.fromisoformat(r.timestamp) > cutoff
            ]
            self._save_data()
        
        return record
    
    def get_monthly_usage(
        self, 
        year_month: Optional[str] = None,
        project: Optional[str] = None
    ) -> Tuple[float, int, int]:
        """
        获取月度使用情况
        
        Args:
            year_month: 年月 (格式: "2026-03")，默认本月
            project: 项目名称
        
        Returns:
            (总成本, 输入token数, 输出token数)
        """
        if year_month is None:
            year_month = datetime.now().strftime("%Y-%m")
        
        total_cost = 0.0
        total_input = 0
        total_output = 0
        
        for record in self.usage_records:
            record_month = record.timestamp[:7]
            if record_month == year_month:
                if project is None or record.project == project:
                    total_cost += record.cost
                    total_input += record.input_tokens
                    total_output += record.output_tokens
        
        return total_cost, total_input, total_output
    
    def check_alert(self, project: Optional[str] = None) -> Optional[Alert]:
        """
        检查预算预警
        
        Args:
            project: 项目名称
        
        Returns:
            Alert对象或None
        """
        budget_id = project or "default"
        budget = self.budgets.get(budget_id)
        
        if not budget:
            return None
        
        current_usage, _, _ = self.get_monthly_usage(project=project)
        percentage = current_usage / budget.monthly_limit if budget.monthly_limit > 0 else 0
        
        thresholds = self.config.get("alert_thresholds", {})
        
        if percentage >= thresholds.get("critical", 1.0):
            level = AlertLevel.CRITICAL
            message = f"🚨 预算已超支！已使用 {percentage*100:.1f}%"
        elif percentage >= thresholds.get("danger", 0.8):
            level = AlertLevel.DANGER
            message = f"⚠️ 预算即将用完！已使用 {percentage*100:.1f}%"
        elif percentage >= thresholds.get("warning", 0.5):
            level = AlertLevel.WARNING
            message = f"💡 预算使用过半，已使用 {percentage*100:.1f}%"
        else:
            level = AlertLevel.NORMAL
            message = f"✅ 预算充足，已使用 {percentage*100:.1f}%"
        
        return Alert(
            level=level,
            message=message,
            current_usage=current_usage,
            budget_limit=budget.monthly_limit,
            percentage=percentage,
            timestamp=datetime.now().isoformat()
        )
    
    def generate_report(
        self, 
        period: str = "daily",
        project: Optional[str] = None
    ) -> Dict:
        """
        生成消费报告
        
        Args:
            period: 周期 (daily/weekly/monthly)
            project: 项目名称
        
        Returns:
            报告数据
        """
        now = datetime.now()
        
        if period == "daily":
            start_time = now - timedelta(days=1)
            title = "日报"
        elif period == "weekly":
            start_time = now - timedelta(weeks=1)
            title = "周报"
        else:  # monthly
            start_time = now - timedelta(days=30)
            title = "月报"
        
        # 筛选记录
        filtered_records = [
            r for r in self.usage_records
            if datetime.fromisoformat(r.timestamp) >= start_time
            and (project is None or r.project == project)
        ]
        
        # 统计数据
        total_cost = sum(r.cost for r in filtered_records)
        total_input = sum(r.input_tokens for r in filtered_records)
        total_output = sum(r.output_tokens for r in filtered_records)
        total_calls = len(filtered_records)
        
        # 按模型统计
        model_stats = {}
        for r in filtered_records:
            if r.model not in model_stats:
                model_stats[r.model] = {"cost": 0, "calls": 0, "tokens": 0}
            model_stats[r.model]["cost"] += r.cost
            model_stats[r.model]["calls"] += 1
            model_stats[r.model]["tokens"] += r.input_tokens + r.output_tokens
        
        # 按任务类型统计
        task_stats = {}
        for r in filtered_records:
            task = r.task_type or "unknown"
            if task not in task_stats:
                task_stats[task] = {"cost": 0, "calls": 0}
            task_stats[task]["cost"] += r.cost
            task_stats[task]["calls"] += 1
        
        return {
            "title": f"Token消费{title}",
            "period": period,
            "generated_at": now.isoformat(),
            "summary": {
                "total_cost": round(total_cost, 4),
                "total_input_tokens": total_input,
                "total_output_tokens": total_output,
                "total_calls": total_calls
            },
            "by_model": model_stats,
            "by_task": task_stats
        }
    
    def get_budget_status(self, project: Optional[str] = None) -> Dict:
        """
        获取预算状态
        
        Args:
            project: 项目名称
        
        Returns:
            预算状态详情
        """
        budget_id = project or "default"
        budget = self.budgets.get(budget_id)
        
        if not budget:
            return {"error": "未设置预算"}
        
        current_usage, input_tokens, output_tokens = self.get_monthly_usage(project=project)
        remaining = budget.monthly_limit - current_usage
        percentage = (current_usage / budget.monthly_limit * 100) if budget.monthly_limit > 0 else 0
        
        alert = self.check_alert(project)
        
        return {
            "project": project or "default",
            "budget_limit": budget.monthly_limit,
            "currency": budget.currency,
            "current_usage": round(current_usage, 4),
            "remaining": round(remaining, 4),
            "usage_percentage": round(percentage, 2),
            "total_input_tokens": input_tokens,
            "total_output_tokens": output_tokens,
            "alert_level": alert.level.value if alert else "normal",
            "alert_message": alert.message if alert else "正常",
            "days_in_month": datetime.now().day
        }


# 便捷函数
def get_manager(data_dir: str = "./data") -> TokenBudgetManager:
    """获取管理器实例"""
    return TokenBudgetManager(data_dir)
