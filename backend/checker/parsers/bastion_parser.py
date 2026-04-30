import json
import yaml
from .base import BaseParser, ParseResult, ConfigItem


class BastionParser(BaseParser):
    def parse(self, text: str) -> ParseResult:
        items = []
        try:
            data = json.loads(text)
            self._flatten('config', data, items)
            return ParseResult('bastion', items)
        except (json.JSONDecodeError, TypeError):
            pass
        try:
            data = yaml.safe_load(text)
            if isinstance(data, dict):
                self._flatten('config', data, items)
                return ParseResult('bastion', items)
        except yaml.YAMLError:
            pass
        for i, line in enumerate(self._lines(text), 1):
            stripped = line.strip()
            if not stripped or stripped.startswith('#') or stripped.startswith('//'):
                continue
            for sep in [': ', ' = ', ':']:
                if sep in stripped:
                    key, _, val = stripped.partition(sep)
                    items.append(ConfigItem(key.strip(), val.strip(), i))
                    break
        return ParseResult('bastion', items)

    def _flatten(self, prefix, data, items, depth=0):
        if depth > 5:
            return
        if isinstance(data, dict):
            for k, v in data.items():
                full_key = f'{prefix}.{k}'
                if isinstance(v, (dict, list)):
                    self._flatten(full_key, v, items, depth + 1)
                else:
                    items.append(ConfigItem(full_key, str(v)))
        elif isinstance(data, list):
            for i, v in enumerate(data):
                full_key = f'{prefix}[{i}]'
                if isinstance(v, (dict, list)):
                    self._flatten(full_key, v, items, depth + 1)
                else:
                    items.append(ConfigItem(full_key, str(v)))
