# Token预算管家 - 测试套件

import unittest
import os
import json
import tempfile
import shutil
from budget_manager import TokenBudgetManager, AlertLevel


class TestTokenBudgetManager(unittest.TestCase):
    """测试Token预算管家"""
    
    def setUp(self):
        """测试前准备"""
        self.test_dir = tempfile.mkdtemp()
        self.manager = TokenBudgetManager(data_dir=self.test_dir)
    
    def tearDown(self):
        """测试后清理"""
        shutil.rmtree(self.test_dir)
    
    def test_set_budget(self):
        """测试设置预算"""
        budget = self.manager.set_budget(1000, "CNY", "test_project")
        
        self.assertEqual(budget.monthly_limit, 1000)
        self.assertEqual(budget.currency, "CNY")
        self.assertEqual(budget.project_name, "test_project")
        
        # 验证已保存
        self.assertIn("test_project", self.manager.budgets)
    
    def test_record_usage(self):
        """测试记录使用"""
        record = self.manager.record_usage(
            model="gpt-4o",
            input_tokens=1000,
            output_tokens=500,
            cost=0.05,
            currency="CNY",
            task_type="code_generation"
        )
        
        self.assertEqual(record.model, "gpt-4o")
        self.assertEqual(record.input_tokens, 1000)
        self.assertEqual(record.cost, 0.05)
        
        # 验证已保存
        self.assertEqual(len(self.manager.usage_records), 1)
    
    def test_get_monthly_usage(self):
        """测试获取月度使用"""
        # 记录一些使用
        self.manager.record_usage("gpt-4o", 1000, 500, 0.05, "CNY")
        self.manager.record_usage("kimi", 2000, 1000, 0.02, "CNY")
        
        cost, input_tokens, output_tokens = self.manager.get_monthly_usage()
        
        self.assertAlmostEqual(cost, 0.07, places=2)
        self.assertEqual(input_tokens, 3000)
        self.assertEqual(output_tokens, 1500)
    
    def test_check_alert(self):
        """测试预警检查"""
        # 设置预算
        self.manager.set_budget(100, "CNY")
        
        # 未超预算
        alert = self.manager.check_alert()
        self.assertEqual(alert.level, AlertLevel.NORMAL)
        
        # 使用50%
        self.manager.record_usage("gpt-4o", 10000, 5000, 50, "CNY")
        alert = self.manager.check_alert()
        self.assertEqual(alert.level, AlertLevel.WARNING)
        
        # 使用80%
        self.manager.record_usage("gpt-4o", 10000, 5000, 35, "CNY")
        alert = self.manager.check_alert()
        self.assertEqual(alert.level, AlertLevel.DANGER)
        
        # 超支
        self.manager.record_usage("gpt-4o", 10000, 5000, 30, "CNY")
        alert = self.manager.check_alert()
        self.assertEqual(alert.level, AlertLevel.CRITICAL)
    
    def test_generate_report(self):
        """测试生成报告"""
        # 记录一些数据
        self.manager.record_usage("gpt-4o", 1000, 500, 0.05, "CNY", "code_generation")
        self.manager.record_usage("kimi", 2000, 1000, 0.02, "CNY", "simple_qa")
        
        report = self.manager.generate_report("daily")
        
        self.assertEqual(report['period'], 'daily')
        self.assertIn('summary', report)
        self.assertIn('by_model', report)
        self.assertIn('by_task', report)
        
        summary = report['summary']
        self.assertAlmostEqual(summary['total_cost'], 0.07, places=2)
        self.assertEqual(summary['total_calls'], 2)
    
    def test_get_budget_status(self):
        """测试获取预算状态"""
        self.manager.set_budget(1000, "CNY")
        self.manager.record_usage("gpt-4o", 1000, 500, 100, "CNY")
        
        status = self.manager.get_budget_status()
        
        self.assertEqual(status['budget_limit'], 1000)
        self.assertEqual(status['current_usage'], 100)
        self.assertEqual(status['usage_percentage'], 10.0)
        self.assertEqual(status['remaining'], 900)
    
    def test_data_persistence(self):
        """测试数据持久化"""
        # 设置预算并记录使用
        self.manager.set_budget(500, "CNY", "persistent_test")
        self.manager.record_usage("gpt-4o", 1000, 500, 0.05, "CNY")
        
        # 创建新的管理器实例
        new_manager = TokenBudgetManager(data_dir=self.test_dir)
        
        # 验证数据已加载
        self.assertIn("persistent_test", new_manager.budgets)
        self.assertEqual(len(new_manager.usage_records), 1)


class TestConfig(unittest.TestCase):
    """测试配置"""
    
    def test_config_loading(self):
        """测试配置加载"""
        self.assertTrue(os.path.exists('config.json'))
        
        with open('config.json', 'r') as f:
            config = json.load(f)
        
        self.assertIn('alert_thresholds', config)
        self.assertIn('warning', config['alert_thresholds'])
        self.assertIn('danger', config['alert_thresholds'])
        self.assertIn('critical', config['alert_thresholds'])


if __name__ == '__main__':
    unittest.main(verbosity=2)
