import xml.etree.ElementTree as ET
import json
from .base import BaseParser, ParseResult, ConfigItem


class VulnScannerParser(BaseParser):
    def parse(self, text: str) -> ParseResult:
        items = []
        text_stripped = text.strip()
        if text_stripped.startswith('<'):
            try:
                root = ET.fromstring(text_stripped)
                for report_item in root.iter('ReportItem'):
                    plugin_id = report_item.get('pluginID', '')
                    plugin_name = report_item.get('pluginName', '')
                    severity = report_item.get('severity', '')
                    for tag in ['risk_factor', 'cvss_base_score', 'description']:
                        elem = report_item.find(tag)
                        if elem is not None and elem.text:
                            items.append(ConfigItem(f'vuln_{plugin_id}_{tag}', elem.text.strip(), 0))
                    items.append(ConfigItem(f'vuln_{plugin_id}_name', plugin_name, 0))
                    items.append(ConfigItem(f'vuln_{plugin_id}_severity', severity, 0))
            except ET.ParseError:
                pass
        if not items:
            try:
                data = json.loads(text_stripped)
                if isinstance(data, list):
                    for i, vuln in enumerate(data):
                        for k, v in vuln.items():
                            items.append(ConfigItem(f'vuln_{i}_{k}', str(v), 0))
                elif isinstance(data, dict):
                    for k, v in data.items():
                        items.append(ConfigItem(k, str(v) if not isinstance(v, (dict, list)) else json.dumps(v), 0))
            except (json.JSONDecodeError, TypeError):
                pass
        if not items:
            for i, line in enumerate(self._lines(text), 1):
                line = line.strip()
                if not line:
                    continue
                for pattern in ['CVE-', 'CVSS:', 'cvss_score', 'vulnerability:']:
                    if pattern.lower() in line.lower():
                        parts = line.split(':', 1)
                        if len(parts) == 2:
                            items.append(ConfigItem(parts[0].strip(), parts[1].strip(), i))
        return ParseResult('vuln_scanner', items)
