import pytest
from test_rbac_phase_14 import setup
from app.core.security import create_access_token


@pytest.mark.parametrize('path,body', [
    ('/auth/users', {'full_name': 'Test', 'email': 'user@example.com', 'password': 'secret123', 'role': 'MANAGER'}),
    ('/auth/users', {'email': 'user@example.com', 'password': 'secret123456789', 'role': 'MANAGER'}),
    ('/auth/login', {'email': 'bad-email', 'password': 'secret123456789'}),
    ('/auth/login', {'email': 'admin@example.com', 'password': {'key': 'secret123456789'}}),
])
def test_validation_does_not_echo_secrets(setup, path, body):
    client, _, actor_id = setup
    response = client.post(path, json=body, headers={
        'Authorization': f'Bearer {create_access_token(actor_id)}',
    })
    assert response.status_code == 422
    assert 'secret123' not in response.text
    assert all(set(error) == {'loc', 'type'} for error in response.json()['detail'])
