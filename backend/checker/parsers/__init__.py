from .base import BaseParser, ParseResult, ConfigItem
from .detector import detect_device_type, DEVICE_TYPE_MAP
from .server_parser import ServerParser
from .firewall_parser import FirewallParser
from .switch_parser import SwitchParser
from .vpn_parser import VpnParser
from .vuln_scanner_parser import VulnScannerParser
from .log_audit_parser import LogAuditParser
from .bastion_parser import BastionParser

PARSER_MAP = {
    'server': ServerParser(),
    'firewall': FirewallParser(),
    'switch': SwitchParser(),
    'vpn': VpnParser(),
    'vuln_scanner': VulnScannerParser(),
    'log_audit': LogAuditParser(),
    'bastion': BastionParser(),
}


def parse_config(device_type: str, config_text: str) -> ParseResult:
    parser = PARSER_MAP.get(device_type)
    if not parser:
        raise ValueError(f'Unsupported device type: {device_type}')
    return parser.parse(config_text)


__all__ = ['BaseParser', 'ParseResult', 'ConfigItem', 'detect_device_type',
           'PARSER_MAP', 'parse_config', 'DEVICE_TYPE_MAP']
