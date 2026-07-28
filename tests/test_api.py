import pytest
from fastapi.testclient import TestClient
from src.main import app, metrics

client = TestClient(app)


def test_healthz_endpoint_degraded_when_stopped():
    """Test 5: Pipeline henüz başlamadıysa /healthz 503 veya degraded dönmeli."""
    metrics.is_running = False
    metrics.total_frames_processed = 0

    response = client.get("/healthz")

    assert response.status_code == 503
    assert response.json()["detail"] == "Görüntü işleme pipeline'ı henüz hazır değil veya durdu."


def test_healthz_endpoint_healthy_when_running():
    """Test 6: Pipeline çalışırken /healthz 200 OK ve 'healthy' dönmeli."""
    metrics.is_running = True
    metrics.total_frames_processed = 100

    response = client.get("/healthz")

    assert response.status_code == 200
    assert response.json()["status"] == "healthy"
    assert response.json()["processed_frames"] == 100


def test_stats_endpoint_structure():
    """Test 7: /stats endpoint'i istenen JSON metrik yapısını eksiksiz döndürmeli."""
    # Sahte metrikler enjekte et
    metrics.total_frames_processed = 150
    metrics.latest_latency_ms = 24.5
    metrics.analytics_results = {
        "total_crossed": 3,
        "current_zone_violations": 1,
        "active_alerts": ["DİKKAT! ID 2 yasak bölgede!"]
    }

    response = client.get("/stats")

    assert response.status_code == 200
    data = response.json()

    # JSON Şemasının Doğrulanması
    assert "performance" in data
    assert "analytics" in data
    assert data["performance"]["total_processed_frames"] == 150
    assert data["analytics"]["total_line_crossings"] == 3
    assert data["analytics"]["current_zone_violations"] == 1
    assert len(data["analytics"]["active_alerts"]) == 1