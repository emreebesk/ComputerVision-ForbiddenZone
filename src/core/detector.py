from typing import List, Dict, Any
import time
import logging
from ultralytics import YOLO
from deep_sort_realtime.deepsort_tracker import DeepSort


logger = logging.getLogger(__name__)

class ObjectDetector:
    def __init__(self, model_path: str = "yolov8n.pt", conf_threshold: float = 0.5, iou_threshold: float = 0.5):
        """Sadece nesne tespiti yapan modül."""
        self.model = YOLO(model_path)
        self.conf_threshold = conf_threshold
        # 0: human, 2: car, 5: bus, 7: van
        self.target_classes = [0, 2, 5, 7]

    def detect(self, frame) -> List[tuple]:
        results = self.model.predict(
            frame,
            conf=self.conf_threshold,
            classes=self.target_classes,
            verbose=False
        )

        bbs = []
        if results[0].boxes is not None:
            boxes = results[0].boxes.xyxy.cpu().numpy()
            confs = results[0].boxes.conf.cpu().numpy()
            classes = results[0].boxes.cls.cpu().numpy().astype(int)

            for box, conf, cls in zip(boxes, confs, classes):
                x1, y1, x2, y2 = box
                w, h = x2 - x1, y2 - y1
                bbs.append(([x1, y1, w, h], conf, cls))

        return bbs


class ObjectTracker:
    def __init__(self, max_age:int= 30, n_init: int = 3):
        """

        :param max_age: Nesne kaybolduktan sonra kaç frame hafızada kalsın.
        :param n_init:  Bir nesnenin "geçerli" sayılması için üst üste kaç frame tespit edilmesi gerektiği
        """
        logger.info("DeepSort Tracker Başlatılıyor...")
        self.tracker = DeepSort(
            max_age=max_age,
            n_init=n_init,
            nms_max_overlap=1.0,
            max_cosine_distance=0.2
        )

    def update(self, bbs: List[tuple], frame) -> Dict[str, Any]:
        """Tespitleri alır, ID atar ve takip listesini döner."""
        start_time = time.time()
        tracks = self.tracker.update_tracks(bbs, frame=frame)

        tracking_time_ms = (time.time() - start_time) * 1000
        tracked_objects = []

        for track in tracks:
            if not track.is_confirmed():
                continue

            track_id = int(track.track_id)
            ltrb = track.to_ltrb()
            cls = track.get_det_class()

            class_id = int(cls) if cls is not None else -1

            tracked_objects.append({
                "track_id": track_id,
                "class_id": class_id,
                "bbox": [int(x) for x in ltrb]
            })

        return {
            "detections": tracked_objects,
            "tracking_time_ms": tracking_time_ms
        }