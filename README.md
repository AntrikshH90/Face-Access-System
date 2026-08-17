# 🚪 Voltix Home — Smart Face Recognition & Door Access System

<p align="center">
  <img src="https://img.shields.io/badge/Python-3.9+-3776AB?style=for-the-badge&logo=python&logoColor=white" alt="Python" />
  <img src="https://img.shields.io/badge/OpenCV-LBPH-5C3EE8?style=for-the-badge&logo=opencv&logoColor=white" alt="OpenCV" />
  <img src="https://img.shields.io/badge/ESP32--CAM-IoT-E7352C?style=for-the-badge&logo=espressif&logoColor=white" alt="ESP32" />
  <img src="https://img.shields.io/badge/Status-Active-success?style=for-the-badge" alt="Status" />
</p>

An intelligent, lightweight, and privacy-first facial recognition access control system designed for smart homes. Powered by **OpenCV** and integrated seamlessly with **ESP32-CAM** modules and electronic door relays over local Wi-Fi.

---

## 🌟 Key Features

- **⚡ Lightweight & Real-Time (~30+ FPS):** Uses optimized Haar Cascades + Local Binary Patterns Histograms (LBPH). Runs smoothly on standard CPUs, laptops, mini-PCs, or Raspberry Pis without requiring heavy GPUs or complex C++ build compilers.
- **👥 Multi-Person & Natural Group Logging:** Intelligently tracks multiple people at the door simultaneously and creates humanized audit logs:
  - *"Antriksh entered alone at 11:22 PM"*
  - *"Antriksh came with Ayush at 11:23 PM"*
  - *"Antriksh came with 1 guest (unknown) at 11:24 PM"*
  - *"1 Unknown person attempted access at 11:25 PM"*
- **🛡️ Anti-Spam Presence Session Engine:** Employs session-based presence tracking. Logs a visitor **only once per visit** upon arrival and automatically resets only after the door area is clear.
- **🔌 ESP32-CAM & Relay Integration:** Connects directly to ESP32-CAM MJPEG video streams over local Wi-Fi and triggers door unlock signals via non-blocking HTTP requests.
- **🔒 100% Local & Privacy-Focused:** All face processing, authentication decisions, and logs remain strictly inside your local home network (LAN). No cloud subscription or external internet required.
- **📸 Automatic Snapshot Archiving:** Saves timestamped JPEG snapshots of every entry event (authorized & unauthorized attempts) in `snapshots/`.

---

## 🏗️ System Architecture

```mermaid
graph TD
    A[🚪 Visitor Arrives at Main Door] --> B[📷 ESP32-CAM Module]
    B -- "Local Wi-Fi Stream (MJPEG)" --> C[💻 Voltix Home Engine (Python / OpenCV)]
    
    subgraph "Voltix Home Processing Engine"
        C --> D[🔍 Face Detection & Alignment]
        D --> E[🧠 LBPH Feature Extraction & Identification]
        E --> F{Is Authorized?}
    end

    F -- "YES (Family / Friend)" --> G[🟢 Unlock Signal to ESP32 Relay]
    G --> H[🔓 Solenoid Door Lock Opens]
    
    F -- "NO (Stranger)" --> I[🔴 Access Denied - Gate Locked]

    E --> J[📝 Smart Session Presence Logger]
    J --> K[(📁 access_history.csv & .json)]
    J --> L[(📸 snapshots/)]
```

---

## 📁 Repository Structure

```
Face_Access_System/
│
├── final_face_reco_model/         # 🌟 Clean, Production-Ready Modular Engine
│   ├── config.py                  # Stream URLs, relay endpoints, & sensitivity thresholds
│   ├── main.py                    # Main door monitoring & gate access loop
│   ├── face_detector.py           # Face detection, LBPH recognition, & auto-trainer
│   ├── smart_logger.py            # Natural sentence group logging & CSV/JSON exporter
│   ├── gate_controller.py         # Non-blocking ESP32 relay trigger & timer
│   ├── enroll_user.py             # User enrollment tool (Captures & auto-trains)
│   ├── access_history.csv         # Structured entry log file
│   └── README.md                  # Quick-start documentation
│
├── app.py                         # Optional Web Dashboard (Flask-based)
├── camera_stream.py               # Robust threaded camera stream reader
├── haarcascade_frontalface_default.xml # OpenCV Haar Cascade model
└── requirements.txt               # Python package dependencies
```

---

## 🛠️ Hardware Requirements

1. **ESP32-CAM Module** (AI-Thinker or similar) flashed with standard CameraWebServer sketch.
2. **5V Single-Channel Relay Module** (connected to ESP32 GPIO / Door Lock).
3. **12V Solenoid Lock / Magnetic Lock** with power supply.
4. **Host Machine** (Laptop, Desktop PC, or Raspberry Pi 4/5) running on the same local Wi-Fi network.

---

## 🚀 Getting Started

### 1. Clone the Repository
```bash
git clone https://github.com/AntrikshH90/Face-Access-System.git
cd Face-Access-System
```

### 2. Install Dependencies
```bash
pip install opencv-python opencv-contrib-python pillow requests
```

### 3. Enroll Authorized Faces
Run the enrollment helper to register family members:
```bash
cd final_face_reco_model
python enroll_user.py
```
- Type the person's name (e.g., `Antriksh`).
- Look at the camera and press `[C]` or `[SPACE]` to capture 30–50 photos.
- Press `[Q]` when done — the model will train automatically in seconds!

### 4. Configure Camera & Relay
Open [`final_face_reco_model/config.py`](file:///c:/Users/antriksh/Downloads/Face_Access_System/final_face_reco_model/config.py):
```python
# Use 0 for webcam testing, or set your ESP32-CAM stream URL
CAMERA_SOURCE = "http://192.168.1.50:81/stream"

# ESP32 Relay Trigger URL
ESP32_RELAY_TRIGGER_URL = "http://192.168.1.50/control?var=relay&val=1"
```

### 5. Launch Door Monitoring
```bash
python main.py
```
*(Press `q` on the live camera window to safely exit).*

---

## 📊 Sample Access Log (`access_history.csv`)

| Date | Time | Status | Summary | Authorized People | Unknown Count | Snapshot |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| 2026-08-17 | 11:22 PM | `ACCESS GRANTED` | **Antriksh entered alone at 11:22 PM** | Antriksh | 0 | `2026-08-17_232221_access_granted.jpg` |
| 2026-08-17 | 11:23 PM | `ACCESS GRANTED` | **Antriksh came with Ayush at 11:23 PM** | Antriksh, Ayush | 0 | `2026-08-17_232309_access_granted.jpg` |
| 2026-08-17 | 11:24 PM | `ACCESS GRANTED` | **Antriksh came with 1 guest (unknown) at 11:24 PM** | Antriksh | 1 | `2026-08-17_232405_access_granted.jpg` |
| 2026-08-17 | 11:25 PM | `ACCESS DENIED`  | **1 Unknown person attempted access at 11:25 PM** | None | 1 | `2026-08-17_232512_access_denied.jpg` |

---

## 🛡️ License
This project is open-source and available under the [MIT License](LICENSE).
