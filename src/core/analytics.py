import logging
import time
from typing import Tuple, List, Dict, Any

import cv2
import numpy as np

logger = logging.getLogger(__name__)

class WarehouseAnalytics:
    def __init__(self, zone_polygon: List[Tuple[int, int]], count_line: Tuple[Tuple[int, int], Tuple[int, int]], dwell_threshold: float = 10.0):
        """
        :param zone_polygon: Yasak bölgeyi belirten koordinat listesi [(x1,y1), (x2,y2), ...]
        :param count_line: Sayım yapılacak çizginin başlangıç ve bitiş noktası ((x1,y1), (x2,y2))
        :param dwell_threshold: Yasak bölgede kalma sınırı (saniye)
        """
        self.zone_polygon = np.array(zone_polygon, np.int32)
        self.dwell_threshold = dwell_threshold

        if len(count_line) == 2:
            self.p1, self.p2 = count_line[0], count_line[1]
        elif len(count_line) == 4:
            self.p1, self.p2 = (count_line[0], count_line[1]), (count_line[2], count_line[3])
        else:
            raise ValueError("count_line formatı geçersiz!")


        self.zone_timers: Dict[int, float] = {} #Track id: giriş zamanı.
        self.alerted_ids: set = set() #Uyarı verilmiş ID'ler
        self.prev_positions: Dict[int, Tuple[int, int]] = {}

        self.total_crossed = 0
        self.current_zone_violations = 0


    def _get_bottom_center(self, bbox: List[int]) -> Tuple[int, int]:
        """Kişinin ayak hizasını (bounding box alt-orta) döndürür."""
        x1, y1, x2, y2 = bbox
        return int((x1 + x2) / 2), int(y2)

    def _ccw(self, A: Tuple[int, int], B: Tuple[int, int], C: Tuple[int, int]) -> bool:
        """Üç noktanın saat yönünün tersine mi sıralandığını kontrol eder (Kesişim algoritması için)."""
        return (C[1] - A[1]) * (B[0] - A[0]) > (B[1] - A[1]) * (C[0] - A[0])

    def _is_intersecting(self, A: Tuple[int, int], B: Tuple[int, int], C: Tuple[int, int], D: Tuple[int, int]) -> bool:
        """AB çizgisi ile CD çizgisinin kesişip kesişmediğini döndürür."""
        return self._ccw(A, C, D) != self._ccw(B, C, D) and self._ccw(A, B, C) != self._ccw(A, B, D)

    def process(self, tracked_objects: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Gelen takip verilerini işler, metrikleri günceller ve olayları (events) raporlar."""
        current_ids = set()
        self.current_zone_violations = 0
        alerts = []

        for obj in tracked_objects:
            track_id = obj["track_id"]
            bbox = obj["bbox"]
            current_ids.add(track_id)

            pos = self._get_bottom_center(bbox)

            if track_id in self.prev_positions:
                prev_pos = self.prev_positions[track_id]
                # Önceki pozisyon ile şu anki pozisyon vektörü, sayım çizgisini kesiyor mu?
                if self._is_intersecting(self.p1, self.p2, prev_pos, pos):
                    self.total_crossed += 1
                    logger.info(f"Geçiş Algılandı! Track ID: {track_id}, Toplam Geçiş: {self.total_crossed}")

            self.prev_positions[track_id] = pos

            # 2. YASAK BÖLGE VE DWELL TIME MANTIĞI
            # pointPolygonTest: Nokta içerdeyse +1, sınırdaysa 0, dışardaysa -1 döner
            is_inside = cv2.pointPolygonTest(self.zone_polygon, pos, False) >= 0

            if is_inside:
                self.current_zone_violations += 1

                if track_id not in self.zone_timers:
                    # Bölgeye ilk giriş
                    self.zone_timers[track_id] = time.time()
                else:
                    # Bölgede kalmaya devam ediyor, süreyi kontrol et.
                    dwell_time = time.time() - self.zone_timers[track_id]
                    if dwell_time >= self.dwell_threshold and track_id not in self.alerted_ids:
                        alert_msg = f"DİKKAT! ID {track_id} yasak bölgede {dwell_time} saniyedir bulunuyor!"
                        logger.warning(alert_msg)
                        alerts.append(alert_msg)
                        self.alerted_ids.add(track_id)
            else:
                # Kişi bölgeden çıktıysa sayaçları sıfırla.
                if track_id in self.zone_timers:
                    del self.zone_timers[track_id]
                if track_id in self.alerted_ids:
                    self.alerted_ids.remove(track_id)

        # 3. BELLEK TEMİZLİĞİ (Memory Management)
        # Ekrandan tamamen çıkan (tracker'ın sildiği) ID'leri sözlüklerden temizle
        lost_ids = set(self.prev_positions.keys()) - current_ids
        for lost_id in lost_ids:
            self.prev_positions.pop(lost_id, None)
            self.zone_timers.pop(lost_id, None)
            self.alerted_ids.remove(lost_id)

        return {
            "total_crossed": self.total_crossed,
            "current_zone_violations": self.current_zone_violations,
            "active_alerts": alerts
        }
