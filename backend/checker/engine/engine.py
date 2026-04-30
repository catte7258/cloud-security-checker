from typing import List, Dict
from .condition import eval_condition
from .loader import load_rules_for_device


def run_check(standard: str, device_type: str, parsed_config: Dict) -> List[Dict]:
    rules = load_rules_for_device(standard, device_type)
    config_items = parsed_config.get('config_items', [])
    results = []

    for rule in rules:
        condition = rule.get('condition', {})
        try:
            passed = eval_condition(condition, config_items) if condition else True
        except Exception:
            passed = False

        severity = rule.get('severity', 'mid')

        if passed:
            results.append({
                'rule_id': rule['id'],
                'status': 'pass',
                'severity': severity,
                'category': rule.get('category', ''),
                'description': rule.get('description', ''),
                'actual_value': '',
                'expected_value': '',
                'suggestion': '',
            })
        else:
            actual = _describe_actual(condition, config_items)
            expected = _describe_expected(condition)
            results.append({
                'rule_id': rule['id'],
                'status': 'fail',
                'severity': severity,
                'category': rule.get('category', ''),
                'description': rule.get('description', ''),
                'actual_value': actual,
                'expected_value': expected,
                'suggestion': rule.get('remediation', ''),
            })

    return results


def _describe_actual(condition: Dict, config_items: List[Dict]) -> str:
    path = condition.get('path', '')
    if path:
        val = None
        for item in config_items:
            if item['key'] == path:
                val = item['value']
                break
        return str(val) if val is not None else '未配置'
    return ''


def _describe_expected(condition: Dict) -> str:
    op = condition.get('op', 'exists')
    value = condition.get('value')
    if op == 'exists':
        return '应存在'
    if op == 'not_exists':
        return '不应存在'
    if op == 'eq':
        return f'应等于 {value}'
    if op == 'neq':
        return f'不应等于 {value}'
    if op in ('gt', 'gte'):
        return f'应 ≥ {value}'
    if op in ('lt', 'lte'):
        return f'应 ≤ {value}'
    if op == 'in':
        return f'应包含于 {value}'
    if op == 'not_in':
        return f'不应包含 {value}'
    if op == 'regex':
        return f'应匹配正则 {value}'
    return ''
