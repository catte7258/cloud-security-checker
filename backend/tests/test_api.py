import pytest
from django.test import TestCase
from rest_framework.test import APIClient
from checker.models import CheckTask

class TestCheckAPI(TestCase):
    def setUp(self):
        self.client = APIClient()

    def test_device_types_endpoint(self):
        resp = self.client.get('/api/tasks/device_types/')
        assert resp.status_code == 200
        assert 'server' in resp.data

    def test_standards_endpoint(self):
        resp = self.client.get('/api/tasks/standards/')
        assert resp.status_code == 200
        assert 'dengbao_2_3' in resp.data

    def test_detect_endpoint(self):
        resp = self.client.post('/api/tasks/detect/', {
            'config_text': 'PermitRootLogin no\nPasswordAuthentication yes\n'
        }, format='json')
        assert resp.status_code == 200
        assert resp.data['device_type'] == 'server'

    def test_create_check(self):
        resp = self.client.post('/api/tasks/create_check/', {
            'device_type': 'server',
            'device_name': 'Test Server',
            'standard': 'dengbao_2_3',
            'config_text': 'PermitRootLogin yes\nPasswordAuthentication no\nPort 22\n',
        }, format='json')
        assert resp.status_code == 201
        assert resp.data['status'] == 'completed'
        assert 'compliance_rate' in resp.data
