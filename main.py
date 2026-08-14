import cv2
import os
import json

# 1. Initialize face cascade and recognizer
cascade_filename = "haarcascade_frontalface_default.xml"
face_cascade = cv2.CascadeClassifier(cascade_filename)

if face_cascade.empty():
    print(f"[ERROR] Could not load cascade classifier from {cascade_filename}")
    exit(1)

# Check if model exists
model_filename = "trainer.yml"
if not os.path.exists(model_filename):
    print(f"[ERROR] '{model_filename}' not found. Please run 2_train_model.py first.")
    exit(1)

recognizer = cv2.face.LBPHFaceRecognizer_create()
recognizer.read(model_filename)

# 2. Load Names mapping
names_file = "names.json"
if os.path.exists(names_file):
    with open(names_file, "r") as f:
        # json keys are strings, convert them back to integers
        names = {int(k): v for k, v in json.load(f).items()}
else:
    names = {1: "Authorized User"}

# 3. Start Webcam
video = cv2.VideoCapture(0)

print("[INFO] Camera started!")
print("[INFO] Scanning faces for access...")
print("[INFO] Press 'q' key to quit.")

while True:
    ret, frame = video.read()
    if not ret:
        print("[ERROR] Camera not accessible.")
        break

    # Convert frame to grayscale
    gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
    
    # Detect faces
    faces = face_cascade.detectMultiScale(gray, scaleFactor=1.2, minNeighbors=5, minSize=(30, 30))

    access_granted = False

    for (x, y, w, h) in faces:
        # Preprocess ROI: resize to 200x200 and equalize histogram to match training data
        face_roi = gray[y:y+h, x:x+w]
        face_resized = cv2.resize(face_roi, (200, 200))
        face_equalized = cv2.equalizeHist(face_resized)

        # Predict the face
        id, confidence = recognizer.predict(face_equalized)

        # Confidence interpretation in LBPH:
        # Lower confidence number means closer match (0 is perfect match).
        # A distance threshold of 75 works well across lighting variations.
        CONFIDENCE_THRESHOLD = 75
        if confidence < CONFIDENCE_THRESHOLD:
            # We found an authorized user
            user_name = names.get(id, "Unknown")
            access_granted = True
            color = (0, 255, 0)  # Green
            label = f"{user_name} (Dist: {round(confidence)})"
        else:
            # Unknown person
            user_name = "Unknown"
            color = (0, 0, 255)  # Red
            label = f"Unknown (Dist: {round(confidence)})"

        # Draw bounding box on face
        cv2.rectangle(frame, (x, y), (x + w, y + h), color, 2)
        cv2.putText(frame, label, (x + 5, y - 5), cv2.FONT_HERSHEY_SIMPLEX, 0.8, color, 2)

    # Top Banner UI for Gate Status
    if access_granted:
        banner_color = (0, 255, 0)  # Green
        text = "ACCESS GRANTED | GATE OPEN"
    else:
        banner_color = (0, 0, 255)  # Red
        text = "ACCESS DENIED | UNAUTHORIZED"
        
    cv2.rectangle(frame, (0, 0), (frame.shape[1], 50), banner_color, cv2.FILLED)
    cv2.putText(frame, text, (20, 35), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (255, 255, 255), 2)

    cv2.imshow("Gate Access Control System", frame)

    key = cv2.waitKey(1) & 0xFF
    if key == ord('q'):
        break

video.release()
cv2.destroyAllWindows()