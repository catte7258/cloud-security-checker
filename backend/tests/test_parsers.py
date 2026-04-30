import pytest
from checker.parsers.detector import detect_device_type

def test_detect_server():
    text = 'PermitRootLogin no\nPasswordAuthentication yes\nPort 22\n'
    assert detect_device_type(text) == 'server'

def test_detect_firewall():
    text = 'interface GigabitEthernet0/0\n security-level 100\n access-list 100 permit tcp any any\n'
    assert detect_device_type(text) == 'firewall'

def test_detect_switch():
    text = 'interface GigabitEthernet0/1\n port-security enable\n vlan 10\n spanning-tree mode pvst\n'
    assert detect_device_type(text) == 'switch'

def test_detect_vpn():
    text = 'proto udp\nremote 192.168.1.1 1194\nauth SHA512\nca ca.cert\n'
    assert detect_device_type(text) == 'vpn'

def test_detect_vuln_scanner():
    text = '<NessusClientData>\n<ReportItem pluginID="12345" port="80">\ncvss_score: 7.5\n'
    assert detect_device_type(text) == 'vuln_scanner'

def test_detect_log_audit():
    text = '*.* @@192.168.1.100:514\nfacility local0\nlog_format json\n'
    assert detect_device_type(text) == 'log_audit'

def test_detect_bastion():
    text = 'access_policy: ssh\nasset_group: production\ncommand_filter: *\nsession_audit: true\n'
    assert detect_device_type(text) == 'bastion'

def test_detect_unknown():
    assert detect_device_type('some random text without keywords') is None
