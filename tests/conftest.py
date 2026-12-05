import pytest
import os
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from app.core.database import Base, get_db
from app.main import app
from app.models.entities import Role
from app.models.enums import RoleName

TEST_DB_URL = "sqlite:///./test.db"
test_engine = create_engine(TEST_DB_URL, connect_args={"check_same_thread": False})
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=test_engine)

def override_get_db():
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()

app.dependency_overrides[get_db] = override_get_db

@pytest.fixture(scope="session", autouse=True)
def setup_test_db():
    Base.metadata.drop_all(bind=test_engine)
    Base.metadata.create_all(bind=test_engine)
    db = TestingSessionLocal()
    for r_name in RoleName:
        existing = db.query(Role).filter(Role.name == r_name.value).first()
        if not existing:
            db.add(Role(name=r_name.value, description=f"Role {r_name.value}"))
    db.commit()
    db.close()
    yield
    Base.metadata.drop_all(bind=test_engine)
    if os.path.exists("./test.db"):
        try:
            os.remove("./test.db")
        except Exception:
            pass

@pytest.fixture(scope="module")
def client():
    with TestClient(app) as c:
        yield c

@pytest.fixture(scope="module")
def org_admin_token(client):
    reg_data = {
        "name": "ValPharma Global",
        "slug": "valpharma",
        "description": "Biopharma Validation Division",
        "admin_email": "admin@valpharma.com",
        "admin_password": "SecurePassword123!",
        "admin_name": "Dr. Sarah Connor"
    }
    client.post("/api/v1/auth/register-organization", json=reg_data)
    login_resp = client.post("/api/v1/auth/login", json={
        "email": "admin@valpharma.com",
        "password": "SecurePassword123!"
    })
    return login_resp.json()["access_token"]

@pytest.fixture(scope="module")
def org2_admin_token(client):
    reg_data = {
        "name": "BioHealth Solutions",
        "slug": "biohealth",
        "description": "Secondary Org",
        "admin_email": "admin@biohealth.com",
        "admin_password": "SecurePassword123!",
        "admin_name": "Dr. John Smith"
    }
    client.post("/api/v1/auth/register-organization", json=reg_data)
    login_resp = client.post("/api/v1/auth/login", json={
        "email": "admin@biohealth.com",
        "password": "SecurePassword123!"
    })
    return login_resp.json()["access_token"]
