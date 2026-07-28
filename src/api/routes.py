from fastapi import APIRouter, HTTPException
from typing import Dict, Any

router = APIRouter()

# main.py içindeki global metrics nesnesine referans bağlanacak
metrics_ref = None

def init_routes(metrics_object):
    """main.py içindeki global metrik nesnesini route'lara bağlar."""
    global metrics_ref
    metrics_ref = metrics_object

@router.get("/healthz", summary="Sistem Sağlık Kontrolü")
def health_check() -> Dict[str, Any]:
    """Servisin ve arkadaki görüntü işleme pipeline'ının durumunu kontrol eder."""
    if metrics_ref is None:
        raise HTTPException(status_code=500, detail="Metrik servisi başlatılamadı.")

    if not metrics_ref.is_running and metrics_ref.total_frames_processed == 0:
        raise HTTPException(
            status_code=503,
            detail="Görüntü işleme pipeline'ı henüz hazır değil veya durdu."
        )

    return {
        "status": "healthy" if metrics_ref.is_running else "degraded",
        "pipeline_running": metrics_ref.is_running,
        "processed_frames": metrics_ref.total_frames_processed
    }

@router.get("/stats", summary="Anlık Analitik ve Performans Metrikleri")
def get_stats() -> Dict[str, Any]:
    """Sınav gereksinimindeki anlık sayaçları, gecikmeleri ve ihlalleri döner."""
    if metrics_ref is None:
        raise HTTPException(status_code=500, detail="Metrik servisi başlatılamadı.")

    return {
        "performance": {
            "total_processed_frames": metrics_ref.total_frames_processed,
            "frames_dropped": metrics_ref.frames_dropped,
            "latest_latency_ms": metrics_ref.latest_latency_ms,
            "average_latency_ms": metrics_ref.avg_latency_ms
        },
        "analytics": {
            "total_line_crossings": metrics_ref.analytics_results["total_crossed"],
            "current_zone_violations": metrics_ref.analytics_results["current_zone_violations"],
            "active_alerts": metrics_ref.analytics_results["active_alerts"]
        }
    }