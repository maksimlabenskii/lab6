import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from backend.src.user_backend.__main__ import app


def iter_endpoints(router):
    for route in router.routes:
        endpoint = getattr(route, "endpoint", None)
        if endpoint is not None:
            yield endpoint

        included_router = getattr(route, "original_router", None)
        if included_router is not None:
            yield from iter_endpoints(included_router)


@pytest.fixture
def user_data():
    return {"name": "Ivan Ivanov", "age": 20, "male": True}


@pytest.fixture
def api(monkeypatch, user_data):
    get_user = next(
        endpoint
        for endpoint in iter_endpoints(app.router)
        if getattr(endpoint, "__name__", None) == "get_user"
    )
    handler_globals = get_user.__globals__
    user_model = handler_globals["User"]
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )

    try:
        user_model.__table__.create(engine)
        with Session(engine) as session:
            user = user_model(**user_data)
            session.add(user)
            session.flush()
            user_id = user.id
            session.commit()

        monkeypatch.setitem(handler_globals, "Database", lambda: Session(engine))
        with TestClient(app) as client:
            yield client, user_id
    finally:
        engine.dispose()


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
