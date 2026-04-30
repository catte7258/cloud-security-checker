from .base import BaseParser, ParseResult, ConfigItem


class SwitchParser(BaseParser):
    def parse(self, text: str) -> ParseResult:
        items = []
        current_block = None
        for i, line in enumerate(self._lines(text), 1):
            stripped = line.strip()
            if not stripped or stripped.startswith('!') or stripped.startswith('#'):
                continue
            if not stripped.startswith(' '):
                current_block = stripped
                parts = stripped.split(None, 1)
                key = parts[0].rstrip(':')
                val = parts[1] if len(parts) > 1 else ''
                items.append(ConfigItem(key, val, i))
            else:
                parts = stripped.strip().split(None, 1)
                if len(parts) >= 2:
                    key = parts[0].rstrip(':')
                    key = f'{current_block.split()[0]}_{key}' if current_block else key
                    items.append(ConfigItem(key, parts[1], i))
        return ParseResult('switch', items)
