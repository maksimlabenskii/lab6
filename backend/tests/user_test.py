import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from backend.src.user_backend.__main__ import app
from backend.src.user_backend.routers import user as user_router


@pytest.fixture
def user_data():
    return {"name": "Ivan Ivanov", "age": 20, "male": True}


@pytest.fixture
def api(monkeypatch, user_data):
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )

    try:
        user_router.User.__table__.create(engine)
        with Session(engine) as session:
            user = user_router.User(**user_data)
            session.add(user)
            session.flush()
            user_id = user.id
            session.commit()

        monkeypatch.setattr(user_router, "Database", lambda: Session(engine))
        with TestClient(app) as client:
            yield client, user_id
    finally:
        engine.dispose()

    assert response.status_code == 201
    user_id = response.json()
    assert type(user_id) is int
    assert user_id != existing_id

    saved = client.get(app.url_path_for("get_user", user_id=user_id))
    assert saved.status_code == 200
    assert saved.json() == {"id": user_id, **data}

def test_get_existing_user(api, user_data):
    client, user_id = api

    response = client.get(app.url_path_for("get_user", user_id=user_id))

    assert response.status_code == 200
    assert response.json() == {"id": user_id, **user_data}


def test_get_missing_user(api):
    client, user_id = api

    response = client.get(app.url_path_for("get_user", user_id=user_id + 1))

    assert response.status_code == 404
    assert response.json() == {"detail": "User not found"}

def test_create_user(api):
    client, existing_id = api

    data = {"name": "New User", "age": 24, "male": False}

    response = client.post(app.url_path_for("create_user"), json=data)

    assert response.status_code == 201
    user_id = response.json()
    assert type(user_id) is int
    assert user_id != existing_id

    saved = client.get(app.url_path_for("get_user", user_id=user_id))
    assert saved.status_code == 200
    assert saved.json() == {"id": user_id, **data}

def test_create_user_rejects_non_object_body(api):
    client, _ = api

    response = client.post(app.url_path_for("create_user"), json=["New User"])

    assert response.status_code == 422


def test_update_user_name(api, user_data):
    client, user_id = api

    data = {**user_data, "name": "Ivan Updated"}

    response = client.put(
        app.url_path_for("update_user", user_id=user_id), json=data
    )

    assert response.status_code == 204
    assert response.content == b""

    saved = client.get(app.url_path_for("get_user", user_id=user_id))
    assert saved.status_code == 200
    assert saved.json() == {"id": user_id, **data}


def test_delete_user(api):
    client, user_id = api

    response = client.delete(
        app.url_path_for("delete_user"), params={"user_id": user_id}
    )

    assert response.status_code == 204
    assert response.content == b""

    deleted = client.get(app.url_path_for("get_user", user_id=user_id))
    assert deleted.status_code == 404
