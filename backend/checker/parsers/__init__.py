from .base import BaseParser, ParseResult, ConfigItem
from .detector import detect_device_type, DEVICE_TYPE_MAP
from .server_parser import ServerParser
from .firewall_parser import FirewallParser
from .switch_parser import SwitchParser
from .vpn_parser import VpnParser
from .ddos_parser import DdosParser
from .waf_parser import WafParser
from .load_balancer_parser import LoadBalancerParser
from .situational_awareness_parser import SituationalAwarenessParser
from .net_gate_parser import NetGateParser
from .database_parser import DatabaseParser
from .database_audit_parser import DatabaseAuditParser
from .crypto_device_parser import CryptoDeviceParser
from .vuln_scanner_parser import VulnScannerParser
from .log_audit_parser import LogAuditParser
from .bastion_parser import BastionParser

PARSER_MAP = {
    'server': ServerParser(),
    'firewall': FirewallParser(),
    'switch': SwitchParser(),
    'vpn': VpnParser(),
    'ddos': DdosParser(),
    'waf': WafParser(),
    'load_balancer': LoadBalancerParser(),
    'situational_awareness': SituationalAwarenessParser(),
    'net_gate': NetGateParser(),
    'database': DatabaseParser(),
    'database_audit': DatabaseAuditParser(),
    'crypto_device': CryptoDeviceParser(),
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
