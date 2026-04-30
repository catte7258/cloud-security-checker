from typing import Optional

SIGNATURES = [
    ('server', [
        r'sshd_config', r'ListenAddress', r'PermitRootLogin',
        r'PasswordAuthentication', r'pam_tally2', r'sysctl',
        r'HostKey\b', r'UsePAM',
    ]),
    ('firewall', [
        r'running-config', r'interface\s+GigabitEthernet', r'security-level',
        r'object-group', r'access-list', r'firewall', r'zone-pair',
        r'rule\s+\d+\s+permit|deny', r'nat\s+',
    ]),
    ('switch', [
        r'interface\s+GigabitEthernet|FastEthernet|TenGigabitEthernet',
        r'vlan\s+\d+', r'spanning-tree', r'port-security',
        r'mac-address-table', r'snmp-server', r'display current-configuration',
    ]),
    ('vpn', [
        r'remote\s+\d+\.\d+\.\d+\.\d+', r'proto\s+udp|tcp',
        r'auth\s+SHA|MD5', r'encrypt', r'ca\.cert', r'dhcp-option',
        r'openvpn', r'ipsec', r'ike', r'virtual-address',
    ]),
    ('vuln_scanner', [
        r'<NessusClientData|Nessus', r'OpenVAS', r'<scan>',
        r'cve_id', r'cvss_score', r'vulnerability',
        r'<ReportItem', r'pluginID',
    ]),
    ('log_audit', [
        r'syslog', r'log_source', r'audit_log', r'log_collector',
        r'@\d+\.\d+\.\d+\.\d+', r'facility\s+', r'log_format',
        r'syslog-ng', r'rsyslog',
    ]),
    ('bastion', [
        r'堡垒机', r'bastion', r'jumpbox', r'jumpserver',
        r'access_policy', r'asset_group', r'command_filter',
        r'session_audit', r'user_group',
    ]),
]


def detect_device_type(text: str) -> Optional[str]:
    import re
    text_lower = text.lower()
    scores = {}
    for device_type, patterns in SIGNATURES:
        score = 0
        for pattern in patterns:
            if re.search(pattern, text_lower, re.IGNORECASE):
                score += 1
        if score > 0:
            scores[device_type] = score
    if not scores:
        return None
    return max(scores, key=scores.get)


DEVICE_TYPE_MAP = {
    'server': 'server', 'firewall': 'firewall', 'switch': 'switch',
    'vpn': 'vpn', 'vuln_scanner': 'vuln_scanner', 'log_audit': 'log_audit',
    'bastion': 'bastion',
}
