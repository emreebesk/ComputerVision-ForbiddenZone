
Bu proje, kamera (CCTV/IP) görüntülerinden gerçek zamanlı operasyonel içgörüler üretmek, çalışma güvenliğini (Occupational Safety) denetlemek ve araç/personel akışını ölçmek için geliştirilmiş ölçeklenebilir bir bilgisayarla görme (Computer Vision) mimarisidir.

## 🏗 Mimari Şema

Sistem, düşük gecikme (low-latency) ve yüksek esneklik için modüler nesne yönelimli (OOP) yapıda tasarlanmıştır:

```text
[ Video Stream / RTSP ]
          │
          ▼
   [ VideoStream ] (Thread-Safe Buffer & Frame-Dropping Queue)
          │
          ▼
   [ ObjectDetector ] (YOLOv8 Detection)
          │
          ▼
   [ ObjectTracker ] (DeepSORT / ByteTrack Tracking)
          │
          ▼
 [ WarehouseAnalytics ] (Zone Violation, Dwell Time, Line Crossing)
          │
          ├──► Log / Warning System
          └──► FastAPI Metrics State (/healthz, /stats)

# Bağımlılıkları yükleyin
pip install -r requirements.txt

# Testleri koşturun
pytest -v

# Uygulamayı başlatın
python src/main.py