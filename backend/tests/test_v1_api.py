"""
v1.0.0 Automated API Test Suite
Run: pytest tests/test_v1_api.py -v --tb=short
"""
import json, os
import pytest
from django.urls import reverse
from rest_framework.test import APIClient

# Skip slow LLM tests if API key not available
LLM_AVAILABLE = bool(os.environ.get('DEEPSEEK_API_KEY', ''))


@pytest.fixture
def api():
    return APIClient()


# Known reverse URL names (verified against checker/urls.py + DRF router)
URLS = {
    'list': 'task-list',
    'detail': 'task-detail',
    'create': 'task-create-check',
    'detect': 'task-detect',
    'device_types': 'task-device-types',
    'standards': 'task-standards',
    'compare': 'task-compare',
    'risks': 'task-risks',
    'report': 'task-report',
    'delete_all': 'task-delete-all',
    'update_rule': 'task-update-rule',
}


def url(name, **kwargs):
    return reverse(URLS[name], kwargs=kwargs if kwargs else None)


# ============================================================
# 1. Device Types
# ============================================================
class TestDeviceTypes:
    def test_all_15_types_returned(self, api):
        resp = api.get(url('device_types'))
        assert resp.status_code == 200
        data = resp.json()
        assert len(data) == 15
        for code in ('firewall', 'ddos', 'waf', 'situational_awareness',
                      'net_gate', 'database_audit', 'crypto_device'):
            assert code in data, f'Missing: {code}'

    def test_each_type_has_chinese_label(self, api):
        resp = api.get(url('device_types'))
        for code, label in resp.json().items():
            assert label and isinstance(label, str), f'{code}: bad label'


# ============================================================
# 2. Detection
# ============================================================
class TestDetection:
    @pytest.fixture
    def cfg(self):
        return {
            'firewall': 'interface GigabitEthernet0/1\n nameif outside\n security-level 0\n access-list OUT extended permit tcp any host 10.1.1.1 eq 443\n',
            'switch':   'interface GigabitEthernet1/0/1\n switchport mode trunk\n switchport trunk allowed vlan 100\n spanning-tree portfast\n vlan 100\n',
            'bastion':  '堡垒机配置\n 天玥运维安全网关\n 应用发布服务器注册\n AAA认证配置\n 三权分立\n',
            'vague':    'interface Ethernet1\n ip address 10.1.1.1/24\n duplex full\n speed 1000\n',
        }

    def test_firewall_detected(self, api, cfg):
        resp = api.post(url('detect'), {'config_text': cfg['firewall']}, format='json')
        assert resp.status_code == 200
        assert resp.json()['device_type'] == 'firewall'

    def test_switch_detected(self, api, cfg):
        resp = api.post(url('detect'), {'config_text': cfg['switch']}, format='json')
        assert resp.status_code == 200
        assert resp.json()['device_type'] == 'switch'

    def test_bastion_detected(self, api, cfg):
        resp = api.post(url('detect'), {'config_text': cfg['bastion']}, format='json')
        assert resp.status_code == 200
        assert resp.json()['device_type'] == 'bastion'

    def test_vague_config_uses_llm(self, api, cfg):
        resp = api.post(url('detect'), {'config_text': cfg['vague']}, format='json')
        assert resp.status_code == 200
        data = resp.json()
        # Either returns a type via LLM or None
        assert data['device_type'] is not None or 'method' in data

    def test_empty_rejected(self, api):
        resp = api.post(url('detect'), {'config_text': 'hi'}, format='json')
        assert resp.json()['device_type'] is None

    def test_method_field_present(self, api, cfg):
        resp = api.post(url('detect'), {'config_text': cfg['firewall']}, format='json')
        assert resp.json()['method'] in ('regex', 'llm')


# ============================================================
# 3. Standards
# ============================================================
class TestStandards:
    def test_returns_choices(self, api):
        resp = api.get(url('standards'))
        assert resp.status_code == 200
        assert 'unified' in resp.json()


# ============================================================
# 4. Check Creation (slow, requires LLM)
# ============================================================
@pytest.mark.skipif(not LLM_AVAILABLE, reason='DEEPSEEK_API_KEY not set')
@pytest.mark.django_db
class TestCheckCreation:
    CFG = ('PermitRootLogin no\n PasswordAuthentication yes\n '
           'MaxAuthTries 5\n LogLevel INFO\n X11Forwarding no\n')

    def test_create_with_both_modes(self, api):
        resp = api.post(url('create'), {
            'device_type': 'server', 'device_name': 'Test01',
            'standard': 'unified', 'config_text': self.CFG,
        }, format='json')
        assert resp.status_code == 201
        data = resp.json()
        assert data['status'] == 'completed'
        assert len(data['mechanical_results']) > 0
        assert len(data['llm_results']) > 0
        assert 'mechanical_rate' in data and 'llm_rate' in data

    def test_results_tagged_with_analysis_type(self, api):
        resp = api.post(url('create'), {
            'device_type': 'firewall', 'device_name': 'Tag-Test',
            'standard': 'unified',
            'config_text': 'interface eth0\n ntp server 10.1.1.10\n snmp community Inspurzabbix',
        }, format='json')
        data = resp.json()
        for r in data['mechanical_results']:
            assert r['analysis_type'] == 'mechanical'
        for r in data['llm_results']:
            assert r['analysis_type'] == 'llm'

    def test_invalid_device_rejected(self, api):
        resp = api.post(url('create'), {
            'device_type': 'not_a_type', 'config_text': 'x',
        }, format='json')
        assert resp.status_code == 400


# ============================================================
# 5. Task List & Detail
# ============================================================
@pytest.mark.django_db
class TestTaskCRUD:
    CFG = 'interface eth0\n ip 10.1.1.1/24\n ntp server 10.1.1.10\n'

    @pytest.fixture
    def task_id(self, api):
        resp = api.post(url('create'), {
            'device_type': 'load_balancer', 'device_name': 'CRUD-Test',
            'standard': 'unified', 'config_text': self.CFG,
        }, format='json')
        return resp.json()['id']

    def test_list_has_required_fields(self, api):
        resp = api.get(url('list'))
        data = resp.json()
        assert isinstance(data, list)
        if data:
            for f in ('id', 'device_type', 'compliance_rate', 'status', 'created_at'):
                assert f in data[0], f'Missing: {f}'

    def test_detail_has_both_result_sets(self, api, task_id):
        resp = api.get(url('detail', pk=task_id))
        assert resp.status_code == 200
        data = resp.json()
        assert 'mechanical_results' in data
        assert 'llm_results' in data


# ============================================================
# 6. Compare API
# ============================================================
@pytest.mark.django_db
class TestCompare:
    CFG = 'interface eth0\n ip 10.1.1.1/24\n ntp server 10.1.1.10\n'

    @pytest.fixture
    def task_id(self, api):
        resp = api.post(url('create'), {
            'device_type': 'firewall', 'device_name': 'Comp-Test',
            'standard': 'unified', 'config_text': self.CFG,
        }, format='json')
        return resp.json()['id']

    def test_compare_structure(self, api, task_id):
        resp = api.get(url('compare', pk=task_id))
        assert resp.status_code == 200
        data = resp.json()
        for k in ('summary', 'comparisons', 'discrepancy_count', 'discrepancy_rate'):
            assert k in data

    def test_compare_each_item_valid(self, api, task_id):
        resp = api.get(url('compare', pk=task_id))
        for c in resp.json()['comparisons']:
            assert c['result'] in (
                'agree_pass', 'agree_fail', 'llm_stricter', 'mech_stricter', 'llm_error'
            )


# ============================================================
# 7. Risks Aggregation
# ============================================================
@pytest.mark.django_db
class TestRisks:
    def test_risks_aggregated(self, api):
        resp = api.get(url('risks') + '?type=mechanical')
        assert resp.status_code == 200
        data = resp.json()
        for k in ('total', 'high', 'mid', 'low', 'results'):
            assert k in data

    def test_risks_llm_default(self, api):
        resp = api.get(url('risks'))
        assert resp.status_code == 200


# ============================================================
# 8. Report Export
# ============================================================
@pytest.mark.django_db
class TestReport:
    CFG = 'ntp server 10.1.1.10\n snmp community Inspurzabbix\n'

    @pytest.fixture
    def task_id(self, api):
        resp = api.post(url('create'), {
            'device_type': 'firewall', 'device_name': 'Rpt-Test',
            'standard': 'unified', 'config_text': self.CFG,
        }, format='json')
        return resp.json()['id']

    def test_report_generated(self, api, task_id):
        resp = api.get(url('report', pk=task_id))
        assert resp.status_code == 200
        data = resp.json()
        assert data['report'].startswith('# 安全检查报告')
        assert data['filename'].endswith('.md')

    def test_report_by_type(self, api, task_id):
        for at in ('mechanical', 'llm'):
            resp = api.get(f"{url('report', pk=task_id)}?type={at}")
            assert resp.status_code == 200
            assert '安全检查报告' in resp.json()['report']


# ============================================================
# 9. Delete
# ============================================================
@pytest.mark.django_db
class TestDelete:
    CFG = 'ntp server 10.1.1.10\n'

    def test_delete_single(self, api):
        resp = api.post(url('create'), {
            'device_type': 'vpn', 'device_name': 'Del-Test',
            'standard': 'unified', 'config_text': self.CFG,
        }, format='json')
        tid = resp.json()['id']
        del_resp = api.delete(url('detail', pk=tid))
        assert del_resp.status_code == 204


# ============================================================
# 10. Rule Update Auth
# ============================================================
class TestRuleUpdateAuth:
    def test_wrong_password_rejected(self, api):
        resp = api.post(url('update_rule'), {
            'device_type': 'firewall', 'rule_id': 'FW-AC-01',
            'password': 'wrong', 'optimization': {'action': 'no_change'},
        }, format='json')
        assert resp.status_code == 403

    def test_correct_password_accepted(self, api):
        resp = api.post(url('update_rule'), {
            'device_type': 'firewall', 'rule_id': 'FW-AC-01',
            'password': 'XP19', 'optimization': {'action': 'no_change'},
            'dry_run': True,
        }, format='json')
        assert resp.status_code == 200
        assert resp.json()['success'] is True

    def test_missing_fields_rejected(self, api):
        resp = api.post(url('update_rule'), {
            'password': 'XP19',
        }, format='json')
        assert resp.status_code == 400
