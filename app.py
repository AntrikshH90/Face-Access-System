import os
import time
import json
import threading
import cv2
from flask import Flask, render_template, Response, jsonify, request, send_file, send_from_directory

from logger import AccessLogger
from camera_stream import CameraStream
from face_engine import FaceEngine

app = Flask(__name__)

# System Settings File
SETTINGS_FILE = "settings.json"

default_settings = {
    "camera_mode": "webcam",        # "webcam" or "esp32"
    "esp32_ip": "",                 # e.g., "192.168.1.100"
    "esp32_relay_url": "",         # e.g., "http://192.168.1.100/control?var=relay&val=1"
    "confidence_threshold": 75,      # LBPH distance threshold
    "debounce_seconds": 5           # Logging cooldown
}

def load_settings():
    if os.path.exists(SETTINGS_FILE):
        try:
            with open(SETTINGS_FILE, "r") as f:
                s = json.load(f)
                default_settings.update(s)
        except Exception as e:
            print(f"[APP] Error loading settings: {e}")
    return default_settings

def save_settings(new_settings):
    try:
        with open(SETTINGS_FILE, "w") as f:
            json.dump(new_settings, f, indent=2)
    except Exception as e:
        print(f"[APP] Error saving settings: {e}")

# Global Components
settings = load_settings()
logger = AccessLogger(debounce_seconds=settings["debounce_seconds"])
face_engine = FaceEngine()

source = settings["esp32_ip"] if (settings["camera_mode"] == "esp32" and settings["esp32_ip"]) else 0
camera = CameraStream(source=source, esp32_ip=settings["esp32_ip"], esp32_relay_url=settings["esp32_relay_url"])
camera.start()

# State variables
gate_unlocked_until = 0
last_detected_user = "Scanning..."
lock_state = threading.Lock()

def unlock_gate_for(seconds=5):
    global gate_unlocked_until
    with lock_state:
        gate_unlocked_until = time.time() + seconds
    camera.trigger_relay()

def is_gate_unlocked():
    with lock_state:
        return time.time() < gate_unlocked_until

def generate_video_frames():
    global last_detected_user

    while True:
        frame = camera.get_frame()
        if frame is None:
            time.sleep(0.03)
            continue

        # Face Recognition Pipeline
        gray, faces = face_engine.detect_faces(frame)
        access_granted_in_frame = False

        conf_thresh = settings.get("confidence_threshold", 75)

        for (x, y, w, h) in faces:
            name, is_auth, conf = face_engine.predict(gray, (x, y, w, h), confidence_threshold=conf_thresh)

            if is_auth:
                access_granted_in_frame = True
                last_detected_user = name
                color = (0, 255, 0)  # Green
                label = f"{name} (Conf: {round(conf)})"
                
                # Unlock gate and log entry
                unlock_gate_for(5)
                logger.log_entry(name=name, status="GRANTED", event_type="ENTRY", confidence=conf, snapshot_img=frame)
            else:
                last_detected_user = "Unknown"
                color = (0, 0, 255)  # Red
                label = f"Unknown (Dist: {round(conf)})"
                
                # Log unauthorized attempt
                logger.log_entry(name="Unknown Person", status="DENIED", event_type="UNAUTHORIZED_ATTEMPT", confidence=conf, snapshot_img=frame)

            # Draw bounding box
            cv2.rectangle(frame, (x, y), (x + w, y + h), color, 2)
            cv2.rectangle(frame, (x, y - 30), (x + w, y), color, cv2.FILLED)
            cv2.putText(frame, label, (x + 5, y - 8), cv2.FONT_HERSHEY_SIMPLEX, 0.65, (255, 255, 255), 2)

        # Draw Top HUD Banner
        unlocked = is_gate_unlocked()
        if unlocked:
            banner_color = (0, 200, 0)
            text = "ACCESS GRANTED | GATE UNLOCKED"
        else:
            banner_color = (0, 0, 220)
            text = "GATE LOCKED | SCAN FACE TO ACCESS"

        cv2.rectangle(frame, (0, 0), (frame.shape[1], 42), banner_color, cv2.FILLED)
        cv2.putText(frame, text, (15, 28), cv2.FONT_HERSHEY_SIMPLEX, 0.75, (255, 255, 255), 2)

        # Encode as JPEG
        ret, buffer = cv2.imencode('.jpg', frame, [cv2.IMWRITE_JPEG_QUALITY, 80])
        if not ret:
            continue

        frame_bytes = buffer.tobytes()
        yield (b'--frame\r\n'
               b'Content-Type: image/jpeg\r\n\r\n' + frame_bytes + b'\r\n')


# --- REST API ENDPOINTS ---

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/video_feed')
def video_feed():
    return Response(generate_video_frames(), mimetype='multipart/x-mixed-replace; boundary=frame')

@app.route('/snapshots/<filename>')
def serve_snapshot(filename):
    return send_from_directory('snapshots', filename)

@app.route('/api/status', methods=['GET'])
def get_status():
    return jsonify({
        "gate_unlocked": is_gate_unlocked(),
        "camera_mode": settings.get("camera_mode", "webcam"),
        "last_user": last_detected_user,
        "stats": logger.get_stats()
    })

@app.route('/api/logs', methods=['GET'])
def get_logs():
    search = request.args.get('search', '')
    status_filter = request.args.get('status', 'ALL')
    logs = logger.get_logs(search=search, status_filter=status_filter)
    return jsonify(logs)

@app.route('/api/logs/export', methods=['GET'])
def export_excel():
    excel_path = logger.excel_path
    if os.path.exists(excel_path):
        return send_file(excel_path, as_attachment=True, download_name="voltex_access_logs.xlsx")
    return jsonify({"error": "No log file found"}), 404

@app.route('/api/gate/unlock', methods=['POST'])
def manual_unlock():
    unlock_gate_for(5)
    logger.log_entry(name="Administrator", status="GRANTED", event_type="MANUAL_OVERRIDE_UNLOCK", confidence=0)
    return jsonify({"status": "success", "message": "Gate unlocked for 5 seconds"})

@app.route('/api/gate/lock', methods=['POST'])
def manual_lock():
    global gate_unlocked_until
    with lock_state:
        gate_unlocked_until = 0
    return jsonify({"status": "success", "message": "Gate locked"})

@app.route('/api/users', methods=['GET'])
def get_users():
    users = face_engine.get_users_info()
    return jsonify(users)

@app.route('/api/users/add', methods=['POST'])
def add_user():
    data = request.get_json() or {}
    user_name = data.get("name", "").strip().capitalize()
    samples_needed = int(data.get("samples", 20))

    if not user_name:
        return jsonify({"error": "Name is required"}), 400

    dataset_dir = "authorized_faces"
    count = 0
    captured_files = []

    print(f"[APP] Capturing {samples_needed} face photos for user '{user_name}'...")

    for _ in range(samples_needed * 3):
        if count >= samples_needed:
            break

        frame = camera.get_frame()
        if frame is None:
            time.sleep(0.1)
            continue

        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        faces = face_engine.face_cascade.detectMultiScale(gray, scaleFactor=1.1, minNeighbors=5)

        if len(faces) > 0:
            (x, y, w, h) = faces[0]
            face_roi = gray[y:y+h, x:x+w]
            face_resized = cv2.resize(face_roi, (200, 200))
            face_equalized = cv2.equalizeHist(face_resized)

            count += 1
            img_path = os.path.join(dataset_dir, f"{user_name}_{count}_{int(time.time()*1000)}.jpg")
            cv2.imwrite(img_path, face_equalized)
            captured_files.append(img_path)
            time.sleep(0.15)
        else:
            time.sleep(0.05)

    if count == 0:
        return jsonify({"error": "No face detected in camera stream during capture. Look directly at camera."}), 400

    # Auto train model after capturing
    success, msg = face_engine.train()
    return jsonify({
        "status": "success",
        "message": f"Captured {count} photos for {user_name}. {msg}",
        "user_name": user_name,
        "photos_count": count
    })

@app.route('/api/train', methods=['POST'])
def trigger_train():
    success, msg = face_engine.train()
    if success:
        return jsonify({"status": "success", "message": msg})
    else:
        return jsonify({"error": msg}), 400

@app.route('/api/settings', methods=['GET', 'POST'])
def manage_settings():
    global settings, logger, camera
    if request.method == 'GET':
        return jsonify(settings)
    else:
        new_settings = request.get_json() or {}
        settings.update(new_settings)
        save_settings(settings)

        # Apply settings to components
        logger.debounce_seconds = settings.get("debounce_seconds", 5)
        camera.esp32_relay_url = settings.get("esp32_relay_url", "")

        new_source = settings["esp32_ip"] if (settings["camera_mode"] == "esp32" and settings["esp32_ip"]) else 0
        camera.set_source(new_source, esp32_ip=settings.get("esp32_ip", ""))

        return jsonify({"status": "success", "settings": settings})

if __name__ == '__main__':
    print("\n=======================================================")
    print(" VOLTEX FACE ACCESS CONTROL SYSTEM - WEB PORTAL")
    print(" Running at: http://localhost:5000")
    print("=======================================================\n")
    app.run(host='0.0.0.0', port=5000, debug=False, threaded=True)
