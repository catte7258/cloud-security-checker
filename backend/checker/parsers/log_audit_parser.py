import re
from .base import BaseParser, ParseResult, ConfigItem


class LogAuditParser(BaseParser):
    def parse(self, text: str) -> ParseResult:
        items = []
        for i, line in enumerate(self._lines(text), 1):
            stripped = line.strip()
            if not stripped or stripped.startswith('#') or stripped.startswith(';'):
                continue
            if re.match(r'\w+\.\w+\s+@', stripped):
                parts = stripped.split()
                items.append(ConfigItem('log_forward', parts[0], i))
                if len(parts) > 1:
                    items.append(ConfigItem('log_destination', parts[1], i))
                continue
            if '@' in stripped:
                items.append(ConfigItem('log_destination', stripped, i))
                continue
            if '=' in stripped:
                key, _, val = stripped.partition('=')
                items.append(ConfigItem(key.strip(), val.strip(), i))
            elif ':' in stripped:
                key, _, val = stripped.partition(':')
                items.append(ConfigItem(key.strip(), val.strip(), i))
        return ParseResult('log_audit', items)
