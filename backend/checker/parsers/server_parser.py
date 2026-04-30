import re
from .base import BaseParser, ParseResult, ConfigItem


class ServerParser(BaseParser):
    def parse(self, text: str) -> ParseResult:
        items = []
        for i, line in enumerate(self._lines(text), 1):
            line = line.strip()
            if not line or line.startswith('#') or line.startswith(';'):
                continue
            if '=' in line:
                key, _, val = line.partition('=')
                items.append(ConfigItem(key.strip(), val.strip(), i))
            elif re.match(r'^\w+\s+\w+', line):
                parts = line.split(None, 1)
                if len(parts) == 2:
                    items.append(ConfigItem(parts[0], parts[1], i))
        return ParseResult('server', items)
