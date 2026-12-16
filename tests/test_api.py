import pytest
import numpy as np
from fastapi.testclient import TestClient
from app import main

class FakeModel:
    def encode(self, value, **kwargs):
        return np.array([1.,0.]) if isinstance(value,str) else np.array([[1.,0.] for _ in value])

@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("RAGFORGE_JWT_SECRET", "test-secret-only-" * 4)
    monkeypatch.setenv("RAGFORGE_AUTH_DB", str(tmp_path/"users.sqlite3"))
    monkeypatch.setenv("RAGFORGE_DATA_DIR", str(tmp_path/"chroma"))
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    main.vector_client.cache_clear()
    monkeypatch.setattr(main,"model",lambda: FakeModel())
    with TestClient(main.app) as c:
        yield c
    main.vector_client.cache_clear()

def register(c, username):
    r=c.post("/auth/register",json={"username":username,"password":"test-password-123"})
    assert r.status_code==201, r.text
    return {"Authorization":"Bearer "+r.json()["access_token"]}

def test_private_workspaces(client):
    a=register(client,"alice")
    b=register(client,"bob")
    r=client.post("/documents",headers=a,files={"file":("private.txt",b"Alice private evidence","text/plain")})
    assert r.status_code==200,r.text
    assert client.post("/ask",headers=b,json={"question":"private"}).status_code==409
    r=client.post("/ask",headers=a,json={"question":"private"})
    assert r.status_code==200
    assert "Alice private evidence" in r.json()["sources"][0]["text"]

def test_auth_required(client):
    assert client.post("/ask",json={"question":"test"}).status_code==401
    assert client.post("/documents",files={"file":("x.txt",b"x")}).status_code==401
    assert client.post("/ask",headers={"Authorization":"Bearer invalid"},json={"question":"test"}).status_code==401

def test_login_and_duplicate(client):
    register(client,"alice")
    assert client.post("/auth/register",json={"username":"ALICE","password":"test-password-123"}).status_code==409
    assert client.post("/auth/login",json={"username":"alice","password":"wrong-password"}).status_code==401
    assert client.post("/auth/login",json={"username":"alice","password":"test-password-123"}).status_code==200

def test_expired_token(client):
    import jwt, os
    token=jwt.encode({"sub":"a"*32,"exp":1},os.environ["RAGFORGE_JWT_SECRET"],algorithm="HS256")
    assert client.post("/ask",headers={"Authorization":"Bearer "+token},json={"question":"test"}).status_code==401

def test_upload_validation(client):
    a=register(client,"alice")
    assert client.post("/documents",headers=a,files={"file":("x.exe",b"x")}).status_code==415
    assert client.post("/documents",headers=a,files={"file":("x.txt",b"")}).status_code==400
    assert client.post("/documents",headers=a,files={"file":("x.txt",b"x"*(5*1024*1024+1))}).status_code==413
