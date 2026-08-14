import cv2
import os

# Create directory if it doesn't exist
dataset_dir = "authorized_faces"
if not os.path.exists(dataset_dir):
    os.makedirs(dataset_dir)

# Load the Haar Cascade for face detection
cascade_filename = "haarcascade_frontalface_default.xml"
face_cascade = cv2.CascadeClassifier(cascade_filename)

if face_cascade.empty():
    print(f"[ERROR] Could not load cascade classifier from {cascade_filename}")
    exit(1)

# Start webcam
video = cv2.VideoCapture(0)
print("[INFO] Camera started.")

# User Name prompt
user_name = input("Enter user name (e.g., Antriksh): ").strip()
if not user_name:
    print("[ERROR] User name cannot be empty.")
    exit(1)

print("\n" + "=" * 50)
print(f" MANUAL FACE CAPTURE FOR: {user_name.capitalize()}")
print(" Instructions:")
print("   - Press 'c' or SPACEBAR to capture a photo")
print("   - Turn head slightly, change expressions between captures")
print("   - Press 'q' when finished capturing")
print("=" * 50 + "\n")

# Find existing count for this user to avoid overwriting existing photos
user_cap = user_name.capitalize()
existing_files = [
    f for f in os.listdir(dataset_dir) 
    if f.lower().endswith(('.jpg', '.jpeg', '.png')) and (f.startswith(f"{user_cap}_") or f.startswith(f"{user_name}_"))
]
count = len(existing_files)
max_images = 100

while True:
    ret, frame = video.read()
    if not ret:
        print("[ERROR] Camera not accessible.")
        break

    # Convert to grayscale
    gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
    
    # Detect faces
    faces = face_cascade.detectMultiScale(gray, scaleFactor=1.1, minNeighbors=5, minSize=(30, 30))

    # Draw bounding boxes on faces
    for (x, y, w, h) in faces:
        cv2.rectangle(frame, (x, y), (x + w, y + h), (0, 255, 0), 2)

    # Top info banner
    cv2.rectangle(frame, (0, 0), (frame.shape[1], 65), (0, 0, 0), cv2.FILLED)
    cv2.putText(frame, f"User: {user_cap}  |  Captured: {count}", (15, 25), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
    cv2.putText(frame, "[C / SPACE] Capture Photo  |  [Q] Save & Exit", (15, 52), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (0, 255, 255), 2)

    cv2.imshow("Manual Face Capture", frame)

    key = cv2.waitKey(1) & 0xFF
    
    # Capture photo when pressing 'c' or SPACEBAR (ASCII 32)
    if key == ord('c') or key == 32:
        if len(faces) == 0:
            print("[WARNING] No face detected! Please look at the camera.")
        else:
            # If multiple faces detected, select the largest bounding box
            sorted_faces = sorted(faces, key=lambda f: f[2] * f[3], reverse=True)
            (x, y, w, h) = sorted_faces[0]
            
            count += 1
            # Crop, scale to 200x200, and equalize histogram for lighting balance
            face_roi = gray[y:y+h, x:x+w]
            face_resized = cv2.resize(face_roi, (200, 200))
            face_equalized = cv2.equalizeHist(face_resized)

            face_img_path = os.path.join(dataset_dir, f"{user_cap}_{count}.jpg")
            cv2.imwrite(face_img_path, face_equalized)
            print(f"[INFO] Saved photo #{count} -> {face_img_path}")

            # Green flash border effect for instant visual feedback
            flash_frame = frame.copy()
            cv2.rectangle(flash_frame, (0, 0), (frame.shape[1], frame.shape[0]), (0, 255, 0), 12)
            cv2.putText(flash_frame, "PHOTO CAPTURED!", (frame.shape[1] // 2 - 120, frame.shape[0] // 2),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.9, (0, 255, 0), 3)
            cv2.imshow("Manual Face Capture", flash_frame)
            cv2.waitKey(180)

    elif key == ord('q'):
        print("[INFO] Capture ended by user.")
        break

video.release()
cv2.destroyAllWindows()
print(f"\n[INFO] Total {count} images saved for '{user_cap}' in '{dataset_dir}'.")
print("[INFO] Next step: Run 'python 2_train_model.py' to train the recognizer with your new photos!")

