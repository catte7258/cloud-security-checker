import re
from typing import Any, Dict, List


def eval_condition(condition: Dict, config_items: List[Dict]) -> bool:
    if 'all' in condition:
        return all(eval_condition(sub, config_items) for sub in condition['all'])
    if 'any' in condition:
        return any(eval_condition(sub, config_items) for sub in condition['any'])
    if 'not' in condition:
        return not eval_condition(condition['not'], config_items)

    op = condition.get('op', 'exists')
    path = condition.get('path', '')
    expected = condition.get('value')

    actual = _find_value(path, config_items)

    if op == 'exists':
        return actual is not None
    if op == 'not_exists':
        return actual is None
    if actual is None:
        return False

    if op == 'eq':
        return _normalize(actual) == _normalize(expected)
    if op == 'neq':
        return _normalize(actual) != _normalize(expected)
    if op == 'gt':
        return _to_float(actual) > _to_float(expected)
    if op == 'gte':
        return _to_float(actual) >= _to_float(expected)
    if op == 'lt':
        return _to_float(actual) < _to_float(expected)
    if op == 'lte':
        return _to_float(actual) <= _to_float(expected)
    if op == 'in':
        actual_str = str(actual).lower()
        return any(str(v).lower() in actual_str for v in (expected if isinstance(expected, list) else [expected]))
    if op == 'not_in':
        actual_str = str(actual).lower()
        return not any(str(v).lower() in actual_str for v in (expected if isinstance(expected, list) else [expected]))
    if op == 'regex':
        return bool(re.search(str(expected), str(actual), re.IGNORECASE))

    return False


def _find_value(path: str, config_items: List[Dict]) -> Any:
    for item in config_items:
        if item['key'] == path:
            return item['value']
    return None


def _normalize(v: Any) -> str:
    return str(v).strip().lower()


def _to_float(v: Any) -> float:
    try:
        return float(v)
    except (ValueError, TypeError):
        return 0.0
