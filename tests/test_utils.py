import pytest
from app.utils.security import generate_secure_token

def test_generate_secure_token():
    token = generate_secure_token()
    assert len(token) > 20
    
    token2 = generate_secure_token()
    assert token != token2
