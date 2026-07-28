import threading
import logging
import time
from queue import Queue

import cv2

logger = logging.getLogger(__name__)

class VideoStream:
    def __init__(self, src=0, queue_size=5):
        """
        :param src: Kamera indeksi.
        :param queue_size: Hafızada tutulacak maks frame sayısı.
        """
        self.src = src
        self.stream = cv2.VideoCapture(src)
        self.stopped = False

        self.Q = Queue(maxsize=queue_size)
        self.frames_dropped = 0


    def start(self):
        """Görüntü okuma threadini başlatır"""
        t = threading.Thread(target=self.update, args=(), daemon=True)
        t.start()
        return self

    def update(self):
        while not self.stopped:
            grabbed, frame = self.stream.read()
            if not grabbed:
                logger.warning(f"Video kaynağından kare alınamadı veya yayın bitti.")
                self.stop()
                break

            read_timestamp = time.time()

            if self.Q.full():
                try:
                    self.Q.get_nowait()
                    self.frames_dropped += 1
                except Exception:
                    pass

            self.Q.put((frame, read_timestamp))


    def read(self):
        """Kuyruktaki en eski frame'i ve zaman damgasını döndürür."""
        if not self.Q.empty():
            return self.Q.get()
        return None, None

    def stop(self):
        self.stopped = True
        if self.stream.isOpened():
            self.stream.release()
