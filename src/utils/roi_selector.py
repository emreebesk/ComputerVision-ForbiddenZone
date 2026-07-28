import logging
import cv2
import numpy as np
from typing import List, Tuple, Dict, Any
logger = logging.getLogger(__name__)

class InteractiveROISelector:
    def __init__(self, window_name: str = "ROI and Line Selector") -> None:
        self.window_name = window_name
        self.zone_pts: List[Tuple[int, int]] = []
        self.line_pts: List[Tuple[int, int]] = []
        self.current_mode = "ZONE"


    def _mouse_callback(self, event, x, y, flags, param):
        if event == cv2.EVENT_LBUTTONDOWN:
            if self.current_mode == "ZONE":
                self.zone_pts.append((x, y))
                logger.info(f"Yasak Bölge noktası eklendi: ({x}, {y})")
            elif self.current_mode == "LINE" and len(self.line_pts) < 2:
                self.line_pts.append((x, y))
                logger.info(f"Sayım çizgisi noktası eklendi: ({x}, {y})")

    def select_roi(self, frame: np.ndarray) -> Dict[str, Any]:
        """
        Kullanıcıya ekran açar.
        - Sol tık ile Yasak Bölge noktalarını seç.
        - 'c' tuşuna basarak Bölge seçimini tamamla ve Sayım Çizgisi moduna geç.
        - Çizgi için 2 nokta tıkla ve 'q' veya SPACE basarak bitir.
        - 'r' tuşuna basarak seçimleri sıfırla.
        """
        clone = frame.copy()
        cv2.namedWindow(self.window_name)
        cv2.setMouseCallback(self.window_name, self._mouse_callback)

        logger.info("ROI Seçim Ekranı Açıldı: Sol tıkla nokta ekle, 'c' ile bölgeyi onayla, 'q' ile bitir.")

        while True:
            display_frame = clone.copy()

            # 1. Yasak Bölge Poligonunu Çiz
            if len(self.zone_pts) > 0:
                pts_array = np.array(self.zone_pts, np.int32).reshape((-1, 1, 2))
                # Tamamlandıysa kapalı poligon, seçiliyorsa açık poligon çiz
                is_closed = self.current_mode != "ZONE"
                cv2.polylines(display_frame, [pts_array], is_closed, (0, 0, 255), 2)

                # Noktaları göster
                for pt in self.zone_pts:
                    cv2.circle(display_frame, pt, 4, (0, 0, 255), -1)

            # 2. Sayım Çizgisini Çiz
            if len(self.line_pts) > 0:
                for pt in self.line_pts:
                    cv2.circle(display_frame, pt, 5, (255, 255, 0), -1)
                if len(self.line_pts) == 2:
                    cv2.line(display_frame, self.line_pts[0], self.line_pts[1], (255, 255, 0), 2)

            # Bilgilendirme Metinleri
            if self.current_mode == "ZONE":
                text = "1. YASAK BOLGE: Noktalari secin. Bitince 'c' tusuna basin."
            else:
                text = "2. SAYIM CIZGISI: 2 nokta secin. Bitince 'q' tusuna basin."

            cv2.putText(display_frame, text, (20, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 0), 2)
            cv2.imshow(self.window_name, display_frame)

            key = cv2.waitKey(1) & 0xFF

            # 'c' tuşu: Zone seçimini bitirip çizgi moduna geçer
            if key == ord('c') and self.current_mode == "ZONE":
                if len(self.zone_pts) >= 3:
                    self.current_mode = "LINE"
                    logger.info("Yasak Bölge tamamlandı. Sayım çizgisi seçimine geçildi.")
                else:
                    logger.warning("Yasak bölge için en az 3 nokta seçmelisiniz!")

            # 'r' tuşu: Sıfırla
            elif key == ord('r'):
                self.zone_pts.clear()
                self.line_pts.clear()
                self.current_mode = "ZONE"
                logger.info("Seçimler sıfırlandı.")

            # 'q' tuşu veya SPACE: Onayla ve Çık
            elif key == ord('q') or key == 32:
                if len(self.zone_pts) >= 3 and len(self.line_pts) == 2:
                    break
                else:
                    logger.warning("Lütfen hem bölgeyi (min 3 nokta) hem de çizgiyi (tam 2 nokta) tamamlayın!")

        cv2.destroyWindow(self.window_name)

        return {
            "zone_polygon": self.zone_pts,
            "count_line": (self.line_pts[0], self.line_pts[1])
        }