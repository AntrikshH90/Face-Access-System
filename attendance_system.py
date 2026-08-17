import cv2
import time
from face_engine import FaceEngine

# Initialize the FaceEngine you already have built-in!
face_engine = FaceEngine()

print("Encoding known faces... (Using existing trainer.yml)")
if not face_engine.is_trained:
    print("Warning: Model not trained! Please run 2_train_model.py first.")

# Initialize the webcam
cap = cv2.VideoCapture(0)
print("Starting webcam. Press 'q' to quit.")

# Simple function to log attendance just like the video
def markAttendance(name):
    from datetime import datetime
    with open('Attendance.csv', 'a+') as f:
        f.seek(0)
        myDataList = f.readlines()
        nameList = [line.split(',')[0] for line in myDataList]
        
        # If the person is not already in the file today, add them
        if name not in nameList:
            now = datetime.now()
            dtString = now.strftime('%H:%M:%S')
            dateString = now.strftime('%d/%m/%Y')
            f.writelines(f'\n{name},{dtString},{dateString}')

while True:
    success, img = cap.read()
    if not success:
        print("Failed to capture video.")
        break
        
    # FaceEngine expects grayscale image for detection
    gray, faces = face_engine.detect_faces(img)

    for (x, y, w, h) in faces:
        # Predict the face
        name, is_auth, conf = face_engine.predict(gray, (x, y, w, h), confidence_threshold=75)
        
        if is_auth:
            # Match found
            color = (0, 255, 0)
            display_name = name.upper()
            markAttendance(display_name)
        else:
            # No match
            color = (0, 0, 255)
            display_name = "UNKNOWN"

        # Draw box
        cv2.rectangle(img, (x, y), (x + w, y + h), color, 2)
        cv2.rectangle(img, (x, y - 35), (x + w, y), color, cv2.FILLED)
        cv2.putText(img, display_name, (x + 6, y - 6), cv2.FONT_HERSHEY_COMPLEX, 0.8, (255, 255, 255), 2)

    cv2.imshow('Webcam - Attendance System', img)

    if cv2.waitKey(1) & 0xFF == ord('q'):
        break

cap.release()
cv2.destroyAllWindows()
