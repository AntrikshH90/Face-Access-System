# Voltix Home - Smart Door Access System 🚪✨

A lightweight, high-performance face recognition system designed for ESP32-CAM module placed at your main door.

---

## 🌟 Key Features

1. **Smart Group Access & Humanized Logging:**
   - Detects all faces in frame (authorized family members and unknown visitors).
   - Generates natural, human-readable access logs, e.g.:
     - *"Antriksh came with Ayush and 1 guest at 02:19 PM"*
     - *"Antriksh entered alone at 02:19 PM"*
     - *"1 Unknown person attempted access at 02:19 PM"*
   - Automatically saves timestamped snapshots in `snapshots/`.
   - Exports logs to both `access_history.csv` and `access_history.json`.

2. **ESP32-CAM & Relay Integration:**
   - Supports direct MJPEG video stream from ESP32-CAM over WiFi.
   - Triggers relay unlock pulse via HTTP GET signal without freezing video feed.

3. **Zero-Hassle Lightweight AI:**
   - Uses OpenCV LBPH + Haar Cascade.
   - **No heavy C++ compiler (MSVC/dlib) required!**
   - High speed (~30 FPS on standard CPUs).

---

## 📁 Project Structure

```
final_face_reco_model/
│
├── config.py              # Camera source, ESP32 IP, relay URL, and threshold settings
├── main.py                # Main door monitoring application (Run this!)
├── enroll_user.py         # Capture photos of a new person and auto-train model
├── face_detector.py       # Detection, recognition, and training engine
├── gate_controller.py     # Non-blocking ESP32 relay trigger & timer
├── smart_logger.py        # Natural English sentence generator & CSV/JSON logger
└── access_history.csv     # Generated log file of door entries
```

---

## 🚀 Quick Start Guide

### 1. Configure Settings
Open `config.py` and set your camera source:
- For **Laptop/USB Webcam**: `CAMERA_SOURCE = 0`
- For **ESP32-CAM**: `CAMERA_SOURCE = "http://192.168.1.50:81/stream"`
- Set `ESP32_RELAY_TRIGGER_URL = "http://192.168.1.50/control?var=relay&val=1"` if you have a physical relay connected.

### 2. Enroll a Person (Optional if already trained)
To add a new family member:
```bash
python enroll_user.py
```
- Enter their name.
- Press `[C]` or `[SPACE]` to capture 30-50 photos from different angles.
- Press `[Q]` to finish — it will automatically train the model!

### 3. Run Door Monitoring
```bash
python main.py
```
- Press `[Q]` to close the camera window.
