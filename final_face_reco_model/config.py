import os

# Base directory for this module
BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# -------------------------------------------------------------
# CAMERA & ESP32 CONFIGURATION
# -------------------------------------------------------------
# Use 0 for your laptop/PC webcam, or put your ESP32-CAM stream URL
# Example ESP32 URL: "http://192.168.1.50:81/stream"
CAMERA_SOURCE = 0  

# ESP32 Relay / Door Lock Trigger URL
# Example: "http://192.168.1.50/control?var=relay&val=1"
ESP32_RELAY_TRIGGER_URL = ""

# How many seconds to keep the door unlocked
GATE_UNLOCK_DURATION = 5

# -------------------------------------------------------------
# FACE RECOGNITION TUNING
# -------------------------------------------------------------
# LBPH distance threshold:
# Lower value = stricter matching, Higher value = more lenient (70-80 is optimal)
CONFIDENCE_THRESHOLD = 75

# -------------------------------------------------------------
# SMART ANTI-SPAM & SESSION SETTINGS (PREVENTS REPEATED ENTRIES)
# -------------------------------------------------------------
# How many seconds camera must see NO ONE before resetting session (person walked away)
DOOR_CLEAR_RESET_SECONDS = 4.0

# Minimum seconds between logging the exact same person standing continuously
SAME_PERSON_COOLDOWN_SECONDS = 30.0

# -------------------------------------------------------------
# FILE PATHS
# -------------------------------------------------------------
DATASET_DIR = os.path.join(BASE_DIR, "authorized_faces")
MODEL_FILE = os.path.join(BASE_DIR, "face_model.yml")
NAMES_MAP_FILE = os.path.join(BASE_DIR, "names.json")
CASCADE_FILE = os.path.join(BASE_DIR, "haarcascade_frontalface_default.xml")
LOGS_CSV = os.path.join(BASE_DIR, "access_history.csv")
LOGS_JSON = os.path.join(BASE_DIR, "access_history.json")
SNAPSHOTS_DIR = os.path.join(BASE_DIR, "snapshots")
