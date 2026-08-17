import os
import cv2
from config import DATASET_DIR
from face_detector import FaceEngine

def enroll_new_person():
    print("\n" + "=" * 55)
    print("   VOLTIX HOME - REGISTER NEW AUTHORIZED PERSON")
    print("=" * 55)

    name = input("\nEnter person's name (e.g., Antriksh / Ayush): ").strip()
    if not name:
        print("[ERROR] Name cannot be blank.")
        return

    name_clean = name.capitalize()

    # Ensure dataset directory exists
    if not os.path.exists(DATASET_DIR):
        os.makedirs(DATASET_DIR)

    engine = FaceEngine()
    cap = cv2.VideoCapture(0)
    
    if not cap.isOpened():
        print("[ERROR] Cannot access webcam.")
        return

    print("\n" + "-" * 55)
    print(f" Ready to capture photos for: {name_clean}")
    print(" Instructions:")
    print("   * Look straight, smile, tilt head slightly")
    print("   * Press [C] or [SPACE] to capture photo")
    print("   * Capturing 30-50 photos gives high accuracy!")
    print("   * Press [Q] when finished to save & train")
    print("-" * 55 + "\n")

    # Find starting index so we never overwrite
    existing = [f for f in os.listdir(DATASET_DIR) if f.startswith(f"{name_clean}_")]
    count = len(existing)

    while True:
        ret, frame = cap.read()
        if not ret:
            break

        gray, faces = engine.detect_faces(frame)

        # Draw box on detected faces
        for (x, y, w, h) in faces:
            cv2.rectangle(frame, (x, y), (x + w, y + h), (0, 255, 0), 2)

        # Top Banner
        cv2.rectangle(frame, (0, 0), (frame.shape[1], 55), (20, 20, 20), cv2.FILLED)
        cv2.putText(frame, f"User: {name_clean} | Photos Saved: {count}", (15, 24),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.65, (255, 255, 255), 2)
        cv2.putText(frame, "[C/SPACE] Capture | [Q] Done & Train Model", (15, 46),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 255), 1)

        cv2.imshow("Voltix Home - Face Enrollment", frame)
        key = cv2.waitKey(1) & 0xFF

        # Capture on 'c' or SPACEBAR (32)
        if key == ord('c') or key == 32:
            if len(faces) == 0:
                print("[!] No face found. Please face the camera directly.")
            else:
                # Select the largest detected face in frame
                (x, y, w, h) = sorted(faces, key=lambda f: f[2] * f[3], reverse=True)[0]
                count += 1
                
                face_crop = gray[y:y+h, x:x+w]
                face_resized = cv2.resize(face_crop, (200, 200))
                face_equalized = cv2.equalizeHist(face_resized)

                save_path = os.path.join(DATASET_DIR, f"{name_clean}_{count}.jpg")
                cv2.imwrite(save_path, face_equalized)
                print(f"[+] Saved photo #{count}: {save_path}")

        elif key == ord('q'):
            break

    cap.release()
    cv2.destroyAllWindows()

    print(f"\n[INFO] Total {count} images saved for '{name_clean}'.")
    
    # Auto-train immediately
    print("\n[INFO] Training model with latest photos...")
    success, msg = engine.train_from_dataset(DATASET_DIR)
    if success:
        print(f"[SUCCESS] {msg}")
    else:
        print(f"[ERROR] {msg}")

if __name__ == "__main__":
    enroll_new_person()
