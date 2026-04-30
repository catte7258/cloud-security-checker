from .base import BaseParser, ParseResult, ConfigItem


class VpnParser(BaseParser):
    def parse(self, text: str) -> ParseResult:
        items = []
        current_section = None
        for i, line in enumerate(self._lines(text), 1):
            stripped = line.strip()
            if not stripped or stripped.startswith('#') or stripped.startswith(';'):
                continue
            if stripped.endswith('{'):
                current_section = stripped.rstrip(' {')
                items.append(ConfigItem('section', current_section, i))
                continue
            if stripped == '}':
                current_section = None
                continue
            parts = stripped.split(None, 1)
            if len(parts) == 2:
                key = f'{current_section}_{parts[0]}' if current_section else parts[0]
                items.append(ConfigItem(key, parts[1], i))
            elif len(parts) == 1:
                items.append(ConfigItem(parts[0], '', i))
        return ParseResult('vpn', items)
