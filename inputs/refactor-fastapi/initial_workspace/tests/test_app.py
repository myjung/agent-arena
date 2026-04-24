from fastapi.testclient import TestClient

from app import app

client = TestClient(app)


def test_create_and_get():
    r = client.post("/todos", json={"title": "buy milk"})
    assert r.status_code == 200
    tid = r.json()["id"]
    assert r.json()["title"] == "buy milk"
    assert r.json()["done"] is False

    r = client.get(f"/todos/{tid}")
    assert r.status_code == 200
    assert r.json()["title"] == "buy milk"


def test_missing_title_rejected():
    r = client.post("/todos", json={})
    assert r.status_code == 400


def test_list_contains_created():
    r = client.post("/todos", json={"title": "walk dog"})
    tid = r.json()["id"]
    r = client.get("/todos")
    assert r.status_code == 200
    assert any(t["id"] == tid for t in r.json())


def test_patch_toggles_done():
    tid = client.post("/todos", json={"title": "laundry"}).json()["id"]
    r = client.patch(f"/todos/{tid}", json={"done": True})
    assert r.status_code == 200
    assert r.json()["done"] is True


def test_delete_removes():
    tid = client.post("/todos", json={"title": "gone"}).json()["id"]
    assert client.delete(f"/todos/{tid}").status_code == 200
    assert client.get(f"/todos/{tid}").status_code == 404


def test_get_missing_is_404():
    assert client.get("/todos/999999").status_code == 404
