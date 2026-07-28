import time
import pytest
from src.core.analytics import WarehouseAnalytics


@pytest.fixture
def analytics_engine():
    """Testler için standart bir analitik motoru hazırlar."""
    # 100x100 ile 400x400 arasında kare bir yasak bölge
    zone_polygon = [(100, 100), (400, 100), (400, 400), (100, 400)]
    # x=500 hizasında dikey bir sayım çizgisi
    count_line = ((500, 0), (500, 720))

    return WarehouseAnalytics(
        zone_polygon=zone_polygon,
        count_line=count_line,
        dwell_threshold=2.0  # Testlerin hızlı sürmesi için threshold'u 2 saniye yaptık
    )


def test_person_outside_zone(analytics_engine):
    """Test 1: Yasak bölge dışındaki kişi ihlal sayılmamalı."""
    mock_tracked_objects = [
        {"track_id": 1, "class_id": 0, "bbox": [10, 10, 50, 50]}  # Ayak hizası: (30, 50) -> Bölge dışı
    ]

    results = analytics_engine.process(mock_tracked_objects)

    assert results["current_zone_violations"] == 0
    assert len(results["active_alerts"]) == 0


def test_person_inside_zone_detection(analytics_engine):
    """Test 2: Yasak bölge içindeki kişi anında ihlal olarak tespit edilmeli."""
    mock_tracked_objects = [
        {"track_id": 1, "class_id": 0, "bbox": [200, 200, 250, 250]}  # Ayak hizası: (225, 250) -> Bölge içi
    ]

    results = analytics_engine.process(mock_tracked_objects)

    assert results["current_zone_violations"] == 1
    assert len(results["active_alerts"]) == 0  # Henüz 2 saniye dolmadığı için alert üretmemeli


def test_dwell_time_alert_trigger(analytics_engine):
    """Test 3: Bölgede threshold süresinden fazla kalan kişi için UYARI (Alert) üretilmeli."""
    mock_tracked_objects = [
        {"track_id": 1, "class_id": 0, "bbox": [200, 200, 250, 250]}
    ]

    # 1. Giriş
    analytics_engine.process(mock_tracked_objects)

    # Threshold süresini (2sn) simüle etmek için beklet
    time.sleep(2.1)

    # 2. İkinci Kare İşleme
    results = analytics_engine.process(mock_tracked_objects)

    assert results["current_zone_violations"] == 1
    assert len(results["active_alerts"]) == 1
    assert "ID 1 yasak bölgede" in results["active_alerts"][0]


def test_line_crossing_counter(analytics_engine):
    """Test 4: Çizgiyi soldan sağa kesen hareket sayacı +1 artırmalı."""
    # Kare 1: Çizginin solunda (x=450)
    frame1_objects = [{"track_id": 5, "class_id": 0, "bbox": [440, 100, 460, 200]}]
    analytics_engine.process(frame1_objects)

    # Kare 2: Çizginin sağına geçti (x=550) -> Çizgi x=500'de
    frame2_objects = [{"track_id": 5, "class_id": 0, "bbox": [540, 100, 560, 200]}]
    results = analytics_engine.process(frame2_objects)

    assert results["total_crossed"] == 1