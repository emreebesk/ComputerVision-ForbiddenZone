import logging
import threading
import time
from contextlib import asynccontextmanager

from core.detector import ObjectDetector, ObjectTracker
from core.video_stream import VideoStream
from core.analytics import WarehouseAnalytics
from utils.roi_selector import InteractiveROISelector
from api.routes import router as api_router, init_routes

from fastapi import FastAPI, HTTPException

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s"
)
logger = logging.getLogger("MainOrchestrator")

class PipelineMetrics:
    def __init__(self):
        self.is_running = False
        self.total_frames_processed = 0
        self.avg_latency_ms = 0.0
        self.latest_latency_ms = 0.0
        self.frames_dropped = 0
        self.analytics_results = {
            "total_crossed": 0,
            "current_zone_violations": 0,
            "active_alerts": []
        }

metrics = PipelineMetrics()
video_thread = None
stop_event = threading.Event()

def processing_worker(video_source: str):
    logger.info(f"Processing worker başlatılıyor: {video_source}")
    stream = VideoStream(src=video_source, queue_size=5).start()

    initial_frame, _ = stream.read()

    selector = InteractiveROISelector()
    roi_config = selector.select_roi(initial_frame)

    selected_zone = roi_config["zone_polygon"]
    selected_line = roi_config["count_line"]

    logger.info(f"Yasak bölge ve sayım çizgisi seçildi.")

    detector = ObjectDetector(model_path="yolov8n.pt", conf_threshold=0.5)
    tracker = ObjectTracker(max_age=30, n_init=3)

    analytics = WarehouseAnalytics(
        zone_polygon=selected_zone,
        count_line=selected_line,
        dwell_threshold=10.0
    )

    metrics.is_running = True
    total_time_accumulated = 0.0

    try:
        while not stop_event.is_set():
            if stream.stopped:
                logger.info("Video akışı veya kamera bağlantısı sona erdi.")
                break

            frame, read_timestamp = stream.read()
            if frame is None:
                continue

            raw_detections = detector.detect(frame)
            tracked_data = tracker.update(raw_detections, frame)

            results = analytics.process(tracked_data["detections"])

            frame_latency_ms = (time.time() - read_timestamp) * 1000.0

            metrics.total_frames_processed += 1
            metrics.latest_latency_ms = round(frame_latency_ms, 2)
            total_time_accumulated += frame_latency_ms
            metrics.avg_latency_ms = round(total_time_accumulated / metrics.total_frames_processed, 2)
            metrics.frames_dropped = stream.frames_dropped
            metrics.analytics_results = results

    except Exception as e:
        logger.error(f"Worker'da hata: {str(e)}", exc_info=True)
    finally:
        stream.stop()
        metrics.is_running = False
        logger.info("Process worker durduruldu ve kamera kaynağı kapatıldı.")



@asynccontextmanager
async def lifespan(app: FastAPI):
    global video_thread
    video_source = ""
    stop_event.clear()
    video_thread = threading.Thread(
        target=processing_worker,
        args=(video_source,),
        daemon=True
    )
    video_thread.start()
    logger.info("FastAPI sunucusu başlatıldı. Arka plan worker threadi çalışıyor.")

    yield

    stop_event.set()
    if video_thread and video_thread.is_alive():
        video_thread.join(timeout=2.0)
    logger.info("FastAPI sunucusu kapatıldı, arka plan threadleri temizlendi.")


app = FastAPI(
    title= "Vision Analytics API",
    version = "1.0.0",
    lifespan = lifespan
)

init_routes(metrics)
app.include_router(api_router)

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8899, reload=True)