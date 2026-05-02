import pytest
from rest_framework.test import APIClient


@pytest.fixture
def api_client():
    return APIClient()


@pytest.mark.django_db
def test_device_types_endpoint(api_client):
    resp = api_client.get('/api/tasks/device_types/')
    assert resp.status_code == 200
    assert 'server' in resp.data


@pytest.mark.django_db
def test_standards_endpoint(api_client):
    resp = api_client.get('/api/tasks/standards/')
    assert resp.status_code == 200
    assert 'dengbao_2_3' in resp.data


@pytest.mark.django_db
def test_detect_endpoint(api_client):
    resp = api_client.post('/api/tasks/detect/', {
        'config_text': 'PermitRootLogin no\nPasswordAuthentication yes\n'
    }, format='json')
    assert resp.status_code == 200
    assert resp.data['device_type'] == 'server'


@pytest.mark.django_db
def test_create_check(api_client):
    resp = api_client.post('/api/tasks/create_check/', {
        'device_type': 'server',
        'device_name': 'Test Server',
        'standard': 'dengbao_2_3',
        'config_text': 'PermitRootLogin yes\nPasswordAuthentication no\nPort 22\n',
    }, format='json')
    assert resp.status_code == 201
    assert resp.data['status'] == 'completed'
    assert 'compliance_rate' in resp.data
