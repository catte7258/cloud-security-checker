import os
import yaml
from typing import List, Dict
from pathlib import Path

RULES_BASE_DIR = Path(__file__).parent.parent / 'rules'

STANDARD_DIR_MAP = {
    'dengbao_2_3': '等保2.0三级',
    'cloud_security': '云计算服务安全评估',
}


def load_rules(standard: str, device_type: str) -> List[Dict]:
    dir_name = STANDARD_DIR_MAP.get(standard, standard)
    standard_dir = RULES_BASE_DIR / dir_name / device_type
    rules = []
    if not standard_dir.exists():
        return rules
    for fname in sorted(os.listdir(standard_dir)):
        if fname.endswith('.yaml') or fname.endswith('.yml'):
            fpath = standard_dir / fname
            with open(fpath, 'r', encoding='utf-8') as f:
                rule = yaml.safe_load(f)
                if rule and 'id' in rule:
                    rules.append(rule)
    return rules


def load_rules_for_device(standard: str, device_type: str) -> List[Dict]:
    """Load rules that apply to a device type, including 'all' catch-all dirs."""
    rules = load_rules(standard, device_type)
    rules += load_rules(standard, '全设备')
    return rules
