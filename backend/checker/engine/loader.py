import os
import yaml
from typing import List, Dict
from pathlib import Path

RULES_BASE_DIR = Path(__file__).parent.parent / 'rules'


def load_rules_for_device(standard: str, device_type: str) -> List[Dict]:
    """Load all rules for a device type from the unified rules directory."""
    device_dir = RULES_BASE_DIR / device_type
    rules = []
    if not device_dir.exists():
        return rules
    for fname in sorted(os.listdir(device_dir)):
        if fname.endswith('.yaml') or fname.endswith('.yml'):
            fpath = device_dir / fname
            with open(fpath, 'r', encoding='utf-8') as f:
                rule = yaml.safe_load(f)
                if rule and 'id' in rule:
                    rules.append(rule)
    return rules
