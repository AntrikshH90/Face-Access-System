import cv2
import os
import time
from face_engine import FaceEngine
from logger import AccessLogger
from camera_stream import CameraStream

def run_standalone():
    print("\n=======================================================")
    print(" VOLTEX FACE ACCESS CONTROL SYSTEM (STANDALONE ENGINE)")
    print("=======================================================\n")

    face_engine = FaceEngine()
    access_logger = AccessLogger()
    camera = CameraStream(source=0)
    camera.start()

    print("[INFO] Camera stream active. Scanning faces...")
    print("[INFO] Press 'q' key to quit.\n")

    gate_unlocked_until = 0

    while True:
        frame = camera.get_frame()
        if frame is None:
            time.sleep(0.03)
            continue

        gray, faces = face_engine.detect_faces(frame)
        access_granted = False

        for (x, y, w, h) in faces:
            name, is_auth, conf = face_engine.predict(gray, (x, y, w, h), confidence_threshold=75)

            if is_auth:
                access_granted = True
                gate_unlocked_until = time.time() + 5
                color = (0, 255, 0)
                label = f"{name} (Conf: {round(conf)})"
                
                # Log entry to Excel & JSON
                access_logger.log_entry(name=name, status="GRANTED", event_type="ENTRY", confidence=conf, snapshot_img=frame)
            else:
                color = (0, 0, 255)
                label = f"Unknown (Dist: {round(conf)})"
                
                access_logger.log_entry(name="Unknown Person", status="DENIED", event_type="UNAUTHORIZED_ATTEMPT", confidence=conf, snapshot_img=frame)

            cv2.rectangle(frame, (x, y), (x + w, y + h), color, 2)
            cv2.rectangle(frame, (x, y - 30), (x + w, y), color, cv2.FILLED)
            cv2.putText(frame, label, (x + 5, y - 8), cv2.FONT_HERSHEY_SIMPLEX, 0.65, (255, 255, 255), 2)

        # Gate status banner
        if time.time() < gate_unlocked_until:
            banner_color = (0, 200, 0)
            text = "ACCESS GRANTED | GATE UNLOCKED"
        else:
            banner_color = (0, 0, 220)
            text = "ACCESS DENIED / SCANNING | GATE LOCKED"

        cv2.rectangle(frame, (0, 0), (frame.shape[1], 45), banner_color, cv2.FILLED)
        cv2.putText(frame, text, (15, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.75, (255, 255, 255), 2)

        cv2.imshow("Voltex Face Access System", frame)

        key = cv2.waitKey(1) & 0xFF
        if key == ord('q'):
            break

    camera.stop()
    cv2.destroyAllWindows()
    print("[INFO] System shutdown cleanly.")

if __name__ == "__main__":
    run_standalone()