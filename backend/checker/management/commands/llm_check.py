"""
Management command to trigger LLM semantic analysis for a check task.
Usage: python manage.py llm_check <task_id>
"""
import json
import sys
from pathlib import Path
from django.core.management.base import BaseCommand
from checker.models import CheckTask, DeviceConfig
from checker.engine.loader import load_rules_for_device


PROMPT_FILE = Path(__file__).parent.parent.parent.parent / 'llm_prompt.txt'
RESULT_FILE = Path(__file__).parent.parent.parent.parent / 'llm_result.json'


class Command(BaseCommand):
    help = 'Generate LLM analysis prompt for a check task, or apply LLM results'

    def add_arguments(self, parser):
        parser.add_argument('task_id', type=str, help='Task ID to analyze')
        parser.add_argument('--apply', action='store_true',
                          help='Apply results from llm_result.json to the task')

    def handle(self, *args, **options):
        task_id = options['task_id']

        if options['apply']:
            self.apply_results(task_id)
        else:
            self.generate_prompt(task_id)

    def generate_prompt(self, task_id):
        """Generate analysis prompt for the LLM."""
        try:
            task = CheckTask.objects.get(id=task_id)
        except CheckTask.DoesNotExist:
            self.stderr.write(f'Task not found: {task_id}')
            sys.exit(1)

        config = DeviceConfig.objects.get(task=task)
        rules = load_rules_for_device(task.standard, task.device_type)

        # Build rules description
        rules_text = ""
        for i, rule in enumerate(rules, 1):
            rules_text += f"\n### 规则{i}: {rule['id']}\n"
            rules_text += f"- 类别: {rule.get('category', '')}\n"
            rules_text += f"- 等级: {rule.get('severity', '')}\n"
            rules_text += f"- 描述: {rule.get('description', '')}\n"
            if rule.get('condition'):
                rules_text += f"- 检查条件: {json.dumps(rule['condition'], ensure_ascii=False)}\n"
            if rule.get('remediation'):
                rules_text += f"- 基线要求: {rule['remediation'][:500]}\n"

        # Config with line numbers
        lines = config.raw_config.splitlines()
        config_with_lines = "\n".join(f"{i+1:4d}| {line}" for i, line in enumerate(lines))

        prompt = f"""## 任务
分析以下 {task.get_device_type_display()} 配置文件，逐条对照安全基线规则检查是否合规。

## 安全基线规则 ({len(rules)}条)
{rules_text}

## 配置文件
```
{config_with_lines}
```

## 返回格式
请严格按照以下JSON数组格式返回每条规则的检查结果：
```json
[
  {{
    "rule_id": "规则ID",
    "status": "pass或fail",
    "category": "类别",
    "severity": "high或mid",
    "description": "规则描述",
    "actual_value": "实际配置值和行号（如：第2行 PermitRootLogin yes）",
    "expected_value": "基线要求的值（如：应等于 no）",
    "evidence": "配置中对应的原文行（如：第2行: PermitRootLogin yes）",
    "failure_reason": "安全风险分析（不合规时填写，解释为什么不满足会导致什么风险）",
    "suggestion": "整改建议"
  }}
]
```

重要规则：
- 逐条分析，不能跳过任何规则
- 从配置文件中引用具体的行作为证据
- 如果配置文件中不包含某类配置（如SSH配置中没有审计设置），以"此配置文件不包含xxx相关配置"说明
- 如果配置项的缺失本身表示安全（如没有telnet配置=未启用telnet），应判断为合规
- failure_reason仅在status为fail时填写，解释安全风险
"""
        PROMPT_FILE.write_text(prompt, encoding='utf-8')
        self.stdout.write(f'Prompt written to: {PROMPT_FILE}')
        self.stdout.write(f'Rules count: {len(rules)}')
        self.stdout.write(f'Config size: {len(config.raw_config)} chars')
        self.stdout.write(f'\nTask ID: {task_id}')
        self.stdout.write(f'Device: {task.get_device_type_display()}')
        self.stdout.write(f'Please analyze and save results to: {RESULT_FILE}')
        self.stdout.write(f'Then run: python manage.py llm_check {task_id} --apply')

    def apply_results(self, task_id):
        """Apply LLM results from JSON file to the task."""
        if not RESULT_FILE.exists():
            self.stderr.write(f'Result file not found: {RESULT_FILE}')
            sys.exit(1)

        try:
            task = CheckTask.objects.get(id=task_id)
        except CheckTask.DoesNotExist:
            self.stderr.write(f'Task not found: {task_id}')
            sys.exit(1)

        results = json.loads(RESULT_FILE.read_text(encoding='utf-8'))

        # Delete existing results
        task.results.all().delete()

        from checker.models import CheckResult
        high = mid = low = 0
        for r in results:
            actual = r.get('actual_value', '')
            evidence = r.get('evidence', '')
            if evidence:
                actual = f'{actual}\n\n--- 配置证据 ---\n{evidence}' if actual else f'--- 配置证据 ---\n{evidence}'

            CheckResult.objects.create(
                task=task,
                rule_id=r['rule_id'],
                category=r.get('category', ''),
                status=r['status'],
                severity=r.get('severity', 'mid'),
                actual_value=actual,
                expected_value=r.get('expected_value', ''),
                description=r.get('description', ''),
                suggestion=r.get('suggestion', ''),
                failure_reason=r.get('failure_reason', ''),
            )

            if r['status'] == 'fail':
                if r.get('severity') == 'high':
                    high += 1
                elif r.get('severity') == 'mid':
                    mid += 1
                else:
                    low += 1

        total = len(results)
        passed = sum(1 for r in results if r['status'] == 'pass')
        task.compliance_rate = round(passed / total * 100, 1) if total > 0 else 0
        task.high_count = high
        task.mid_count = mid
        task.low_count = low
        task.status = 'completed'
        task.save()

        self.stdout.write(f'Applied {total} results to task {task_id}')
        self.stdout.write(f'Passed: {passed}, Failed: {total - passed}, Rate: {task.compliance_rate}%')
        self.stdout.write(f'High: {high}, Mid: {mid}, Low: {low}')
