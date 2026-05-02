import re
from .base import BaseParser, ParseResult, ConfigItem


class DdosParser(BaseParser):
    SECTION_HEADERS = ['cluster', 'snmp', 'defense', 'protection', 'account',
                       'geoip', 'ntp', 'log_server', 'license', 'version']

    def parse(self, text: str) -> ParseResult:
        items = []
        for i, line in enumerate(self._lines(text), 1):
            stripped = line.strip()
            if not stripped or stripped.startswith('#') or stripped.startswith('!'):
                continue
            parts = stripped.split(None, 1)
            if len(parts) == 2:
                key = parts[0].rstrip(':').lower()
                items.append(ConfigItem(key, parts[1], i))
            else:
                items.append(ConfigItem(stripped.split()[0].lower(), stripped, i))
        return ParseResult('ddos', items)
