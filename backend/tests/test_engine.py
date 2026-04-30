import pytest
from checker.engine.condition import eval_condition

CONFIG_ITEMS = [
    {'key': 'ssh_port', 'value': '22', 'line': 1},
    {'key': 'PermitRootLogin', 'value': 'no', 'line': 2},
    {'key': 'PasswordAuthentication', 'value': 'yes', 'line': 3},
    {'key': 'login_fail_limit', 'value': '3', 'line': 4},
    {'key': 'protocol', 'value': 'ssh', 'line': 5},
    {'key': 'version', 'value': '2.0', 'line': 6},
]

def test_condition_exists():
    assert eval_condition({'path': 'ssh_port', 'op': 'exists'}, CONFIG_ITEMS)

def test_condition_not_exists():
    assert eval_condition({'path': 'nonexistent', 'op': 'not_exists'}, CONFIG_ITEMS)

def test_condition_eq():
    assert eval_condition({'path': 'PermitRootLogin', 'op': 'eq', 'value': 'no'}, CONFIG_ITEMS)

def test_condition_neq():
    assert eval_condition({'path': 'PermitRootLogin', 'op': 'neq', 'value': 'yes'}, CONFIG_ITEMS)

def test_condition_lte():
    assert eval_condition({'path': 'login_fail_limit', 'op': 'lte', 'value': 5}, CONFIG_ITEMS)

def test_condition_gt():
    assert not eval_condition({'path': 'login_fail_limit', 'op': 'gt', 'value': 5}, CONFIG_ITEMS)

def test_condition_in():
    assert eval_condition({'path': 'protocol', 'op': 'in', 'value': ['ssh', 'telnet']}, CONFIG_ITEMS)

def test_condition_not_in():
    assert eval_condition({'path': 'protocol', 'op': 'not_in', 'value': ['rdp', 'vnc']}, CONFIG_ITEMS)

def test_condition_regex():
    assert eval_condition({'path': 'version', 'op': 'regex', 'value': r'^2\.[0-9]'}, CONFIG_ITEMS)

def test_condition_all():
    condition = {
        'all': [
            {'path': 'PermitRootLogin', 'op': 'eq', 'value': 'no'},
            {'path': 'ssh_port', 'op': 'exists'},
        ]
    }
    assert eval_condition(condition, CONFIG_ITEMS)

def test_condition_any():
    condition = {
        'any': [
            {'path': 'nonexistent', 'op': 'exists'},
            {'path': 'ssh_port', 'op': 'exists'},
        ]
    }
    assert eval_condition(condition, CONFIG_ITEMS)

def test_condition_not():
    condition = {'not': {'path': 'nonexistent', 'op': 'exists'}}
    assert eval_condition(condition, CONFIG_ITEMS)
