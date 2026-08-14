import cv2
import numpy as np
import os
from PIL import Image
import json

dataset_dir = "authorized_faces"
cascade_filename = "haarcascade_frontalface_default.xml"
face_cascade = cv2.CascadeClassifier(cascade_filename)
recognizer = cv2.face.LBPHFaceRecognizer_create()

if face_cascade.empty():
    print(f"[ERROR] Could not load cascade classifier from {cascade_filename}")
    exit(1)

def get_images_and_labels(path):
    # Support multiple image formats
    valid_extensions = ('.jpg', '.jpeg', '.png')
    image_paths = [os.path.join(path, f) for f in os.listdir(path) if f.lower().endswith(valid_extensions)]
    
    face_samples = []
    ids = []
    
    # We will map each unique name to an integer ID
    name_to_id = {}
    current_id = 1
    
    for image_path in image_paths:
        # Extract name from filename (e.g., 'Antriksh_1.jpg' -> 'Antriksh')
        filename = os.path.basename(image_path)
        base_name = os.path.splitext(filename)[0]
        
        # Extract the user name part (before the last underscore)
        if "_" in base_name:
            name_part = base_name.rsplit("_", 1)[0]
            name = name_part.strip().capitalize()
        else:
            name = base_name.strip().capitalize()
            
        if name not in name_to_id:
            name_to_id[name] = current_id
            current_id += 1
            
        user_id = name_to_id[name]

        # Load image and convert to grayscale
        PIL_img = Image.open(image_path).convert('L')
        img_numpy = np.array(PIL_img, 'uint8')
        
        # Check image dimensions. If it's already a square cropped face (e.g. from 1_capture_faces.py),
        # avoid running face_cascade detectMultiScale again to prevent double cropping eyes/noses.
        h, w = img_numpy.shape
        if abs(h - w) < 30 and max(h, w) < 300:
            # It's an already cropped face image
            face_cropped = img_numpy
        else:
            # If user provided a raw/uncropped photo, detect the face first
            faces = face_cascade.detectMultiScale(img_numpy, scaleFactor=1.1, minNeighbors=5)
            if len(faces) > 0:
                (fx, fy, fw, fh) = faces[0]
                face_cropped = img_numpy[fy:fy+fh, fx:fx+fw]
            else:
                face_cropped = img_numpy

        # Resize to standard 200x200 and equalize histogram for consistent lighting
        face_resized = cv2.resize(face_cropped, (200, 200))
        face_equalized = cv2.equalizeHist(face_resized)
        
        face_samples.append(face_equalized)
        ids.append(user_id)

    # Invert the dictionary for main.py (id -> name)
    id_to_name = {v: k for k, v in name_to_id.items()}
    return face_samples, ids, id_to_name

print("[INFO] Processing faces and training model... Please wait.")

faces, ids, id_to_name = get_images_and_labels(dataset_dir)

if len(faces) == 0:
    print(f"[ERROR] No training images found in '{dataset_dir}'.")
    exit(1)

# Train the model
recognizer.train(faces, np.array(ids))

# Save the model
recognizer.save("trainer.yml")

# Save the names mapping
with open("names.json", "w") as f:
    json.dump(id_to_name, f)

print(f"[INFO] {len(np.unique(ids))} user(s) trained successfully.")
print(f"[INFO] Registered users: {list(id_to_name.values())}")
print("[INFO] Model saved as 'trainer.yml' and names saved to 'names.json'.")
