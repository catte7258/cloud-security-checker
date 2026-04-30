import re
from .base import BaseParser, ParseResult, ConfigItem


class FirewallParser(BaseParser):
    SECTION_HEADERS = ['interface', 'access-list', 'object-group', 'nat', 'route', 'zone-pair', 'rule']

    def parse(self, text: str) -> ParseResult:
        items = []
        current_section = None
        for i, line in enumerate(self._lines(text), 1):
            stripped = line.strip()
            if not stripped or stripped.startswith('!') or stripped.startswith('#'):
                continue
            first_word = stripped.split()[0].lower() if stripped.split() else ''
            if first_word in self.SECTION_HEADERS:
                current_section = first_word
                items.append(ConfigItem(f'section_{current_section}', stripped, i))
            elif current_section and stripped.startswith(' '):
                sub_parts = stripped.strip().split(None, 1)
                if len(sub_parts) >= 2:
                    key = f'{current_section}_{sub_parts[0]}'
                    items.append(ConfigItem(key, sub_parts[1], i))
                else:
                    items.append(ConfigItem(f'{current_section}_sub', stripped.strip(), i))
            else:
                parts = stripped.split(None, 1)
                if len(parts) == 2:
                    key = parts[0].rstrip(':')
                    items.append(ConfigItem(key, parts[1], i))
        return ParseResult('firewall', items)
