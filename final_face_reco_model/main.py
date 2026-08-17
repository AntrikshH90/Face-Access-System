import cv2
import time
from config import CAMERA_SOURCE, CONFIDENCE_THRESHOLD
from face_detector import FaceEngine
from gate_controller import GateController
from smart_logger import SmartAccessLogger

def run_voltix_home():
    print("\n" + "=" * 60)
    print("   VOLTIX HOME - SMART DOOR ACCESS SYSTEM")
    print("=" * 60)

    # Initialize sub-modules
    face_engine = FaceEngine()
    gate = GateController()
    logger = SmartAccessLogger()

    # Open Camera Stream (Webcam 0 or ESP32-CAM stream URL)
    print(f"\n[INFO] Connecting to camera source: {CAMERA_SOURCE}...")
    cap = cv2.VideoCapture(CAMERA_SOURCE)

    if not cap.isOpened():
        print(f"[ERROR] Could not connect to camera source '{CAMERA_SOURCE}'.")
        print("[TIP] If using ESP32-CAM, check WiFi connection and IP address in config.py.")
        return

    print("[INFO] Camera stream live. Monitoring main door...")
    print("[INFO] Anti-Spam Active: Will only log ONCE per visit session.")
    print("[INFO] Press 'q' on the video window to stop.\n")

    while True:
        ret, frame = cap.read()
        if not ret or frame is None:
            time.sleep(0.05)
            continue

        # 1. Detect faces in frame
        gray, faces = face_engine.detect_faces(frame)

        detected_authorized = []
        unknown_faces_count = 0

        # 2. Identify every person in the frame
        for (x, y, w, h) in faces:
            name, is_auth, conf = face_engine.predict(gray, (x, y, w, h), threshold=CONFIDENCE_THRESHOLD)

            if is_auth:
                detected_authorized.append(name)
                box_color = (0, 255, 0)      # Green for authorized family/friends
                label = f"{name} ({round(conf)})"
            else:
                unknown_faces_count += 1
                box_color = (0, 0, 255)      # Red for unknown visitor
                label = f"Unknown ({round(conf)})"

            # Draw sleek face boxes
            cv2.rectangle(frame, (x, y), (x + w, y + h), box_color, 2)
            cv2.rectangle(frame, (x, y - 28), (x + w, y), box_color, cv2.FILLED)
            cv2.putText(frame, label, (x + 5, y - 8), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (255, 255, 255), 2)

        # 3. Access Decision & Smart Session Logging
        if len(detected_authorized) > 0:
            # Trigger door unlock
            gate.unlock_gate()

        # Update presence session: Logs ONLY ONCE per arrival / visit!
        logger.update_presence(detected_authorized, unknown_faces_count, frame)

        # 4. Top Status Banner on Camera Feed
        if gate.is_unlocked():
            banner_bg = (0, 180, 0)    # Green
            status_title = "[ ACCESS GRANTED ] - DOOR UNLOCKED"
        else:
            banner_bg = (30, 30, 30)   # Dark Gray
            status_title = "[ SCANNING ] - DOOR LOCKED"

        cv2.rectangle(frame, (0, 0), (frame.shape[1], 45), banner_bg, cv2.FILLED)
        cv2.putText(frame, status_title, (15, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.75, (255, 255, 255), 2)

        # Show stream
        cv2.imshow("Voltix Home - Main Door Access", frame)

        # Exit on 'q'
        if cv2.waitKey(1) & 0xFF == ord('q'):
            break

    cap.release()
    cv2.destroyAllWindows()
    print("\n[INFO] Voltix Home system shutdown cleanly.")

if __name__ == "__main__":
    run_voltix_home()
