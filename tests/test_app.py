from pathlib import Path

import pytest

import app as app_module

FIXTURES = Path(app_module.__file__).resolve().parent / "tests" / "fixtures"


@pytest.fixture
def client(monkeypatch):
    monkeypatch.setattr(app_module, "PROCESSED_DIR", FIXTURES)
    app_module.app.config.update(TESTING=True)
    return app_module.app.test_client()


def test_health(client):
    resp = client.get("/health")
    assert resp.status_code == 200
    assert resp.get_json() == {"status": "ok"}


def test_routes_lists_fixture(client):
    resp = client.get("/api/routes")
    assert resp.status_code == 200
    assert "synthetic_route.csv" in resp.get_json()["routes"]


def test_routes_excludes_generated_filtered_outputs(monkeypatch, tmp_path):
    (tmp_path / "demo_route.csv").write_text(
        "timestamp,latitude,longitude\n"
        "2008-10-23T02:53:04,39.9,116.3\n"
        "2008-10-23T02:53:06,39.91,116.31\n"
    )
    (tmp_path / "demo_route_filtered.csv").write_text(
        "timestamp,raw_lat,raw_lon,filtered_lat,filtered_lon\n"
        "2008-10-23T02:53:04,39.9,116.3,39.9,116.3\n"
    )
    monkeypatch.setattr(app_module, "PROCESSED_DIR", tmp_path)
    routes = app_module.app.test_client().get("/api/routes").get_json()["routes"]
    assert "demo_route.csv" in routes
    assert "demo_route_filtered.csv" not in routes


def test_run_returns_full_schema(client):
    resp = client.get("/api/run?route=synthetic_route.csv&measurement_variance=30")
    assert resp.status_code == 200
    data = resp.get_json()
    assert set(data) == {"meta", "raw", "filtered", "series", "metrics", "logs"}
    assert data["meta"]["measurement_variance"] == 30.0
    assert len(data["raw"]) == data["meta"]["num_points"]


def test_run_smoother(client):
    resp = client.get("/api/run?route=synthetic_route.csv&use_smoother=true")
    assert resp.status_code == 200
    assert resp.get_json()["meta"]["use_smoother"] is True


def test_missing_route_is_404(client):
    # default route demo_route.csv is absent from the fixtures dir
    resp = client.get("/api/run")
    assert resp.status_code == 404
    assert "error" in resp.get_json()


@pytest.mark.parametrize("route", ["../secret.csv", "/etc/passwd", "..\\x.csv", "foo.txt", ""])
def test_path_traversal_and_bad_names_rejected(client, route):
    resp = client.get(f"/api/run?route={route}")
    assert resp.status_code in (400, 404)
    assert "error" in resp.get_json()


def test_bad_variance_is_400(client):
    zero = client.get("/api/run?route=synthetic_route.csv&process_variance=0")
    assert zero.status_code == 400
    nonnum = client.get("/api/run?route=synthetic_route.csv&measurement_variance=abc")
    assert nonnum.status_code == 400


def test_negative_noise_is_400(client):
    resp = client.get("/api/run?route=synthetic_route.csv&inject_noise_m=-5")
    assert resp.status_code == 400
