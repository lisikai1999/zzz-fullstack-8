"""API integration tests."""
import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.models.base import init_db, engine
from sqlmodel import SQLModel


@pytest.fixture(autouse=True)
def setup_db():
    SQLModel.metadata.create_all(engine)
    yield
    SQLModel.metadata.drop_all(engine)


client = TestClient(app)


class TestHealthAPI:
    def test_health(self):
        resp = client.get("/api/v1/health")
        assert resp.status_code == 200
        assert resp.json()["status"] == "ok"


class TestStrategyAPI:
    def test_create_and_list_strategy(self):
        resp = client.post("/api/v1/strategies", json={
            "name": "Test Strategy",
            "description": "A test",
            "code": "class Strategy: pass",
        })
        assert resp.status_code == 200
        data = resp.json()
        assert data["strategy"]["name"] == "Test Strategy"
        assert data["version"]["version_number"] == 1

        resp = client.get("/api/v1/strategies")
        assert resp.status_code == 200
        assert len(resp.json()["strategies"]) == 1

    def test_create_version(self):
        resp = client.post("/api/v1/strategies", json={
            "name": "V Test",
            "description": "",
            "code": "v1 code",
        })
        strategy_id = resp.json()["strategy"]["id"]

        resp = client.post(f"/api/v1/strategies/{strategy_id}/versions", json={
            "code": "v2 code",
            "commit_message": "updated",
        })
        assert resp.status_code == 200
        assert resp.json()["version_number"] == 2

    def test_get_templates(self):
        resp = client.get("/api/v1/strategies/templates")
        assert resp.status_code == 200
        templates = resp.json()["templates"]
        assert len(templates) >= 3
        keys = [t["key"] for t in templates]
        assert "ma_crossover" in keys
        assert "momentum" in keys
        assert "mean_reversion" in keys

    def test_delete_strategy(self):
        resp = client.post("/api/v1/strategies", json={
            "name": "To Delete",
            "description": "",
            "code": "code",
        })
        sid = resp.json()["strategy"]["id"]
        resp = client.delete(f"/api/v1/strategies/{sid}")
        assert resp.status_code == 200

        resp = client.get(f"/api/v1/strategies/{sid}")
        assert resp.status_code == 404


class TestBacktestAPI:
    def test_submit_backtest(self):
        resp = client.post("/api/v1/strategies", json={
            "name": "BT Test",
            "description": "",
            "code": "code",
        })
        version_id = resp.json()["version"]["id"]

        resp = client.post("/api/v1/backtests", json={
            "strategy_version_id": version_id,
            "symbol": "000001.SZ",
            "start_date": "2023-01-01",
            "end_date": "2023-12-31",
        })
        assert resp.status_code == 200
        assert "run_id" in resp.json()

    def test_list_backtests(self):
        resp = client.get("/api/v1/backtests")
        assert resp.status_code == 200
        assert "runs" in resp.json()
