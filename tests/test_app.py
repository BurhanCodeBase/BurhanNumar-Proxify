import pytest

from app.main import MAX_NAME_LENGTH, SECURITY_HEADERS, create_app


@pytest.fixture()
def client():
    app = create_app()
    app.config.update(TESTING=True)
    return app.test_client()


def test_health(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.get_json() == {"status": "ok"}


def test_security_headers_present(client):
    response = client.get("/")
    for header, value in SECURITY_HEADERS.items():
        assert response.headers.get(header) == value


def test_list_items(client):
    response = client.get("/api/v1/items")
    assert response.status_code == 200
    assert response.get_json()["items"][0]["name"] == "example"


def test_get_item_not_found(client):
    response = client.get("/api/v1/items/999")
    assert response.status_code == 404


def test_unknown_route_returns_json(client):
    response = client.get("/does-not-exist")
    assert response.status_code == 404
    assert response.is_json


def test_create_item(client):
    response = client.post("/api/v1/items", json={"name": "  new item  "})
    assert response.status_code == 201
    assert response.get_json()["name"] == "new item"
    assert client.get(f"/api/v1/items/{response.get_json()['id']}").status_code == 200


@pytest.mark.parametrize(
    "payload",
    [None, [], {"name": ""}, {"name": "   "}, {"name": 42}, {"name": "x" * (MAX_NAME_LENGTH + 1)}],
)
def test_create_item_rejects_invalid_input(client, payload):
    response = client.post("/api/v1/items", json=payload)
    assert response.status_code == 400


def test_create_item_rejects_non_json(client):
    response = client.post("/api/v1/items", data="name=x", content_type="text/plain")
    assert response.status_code == 400
