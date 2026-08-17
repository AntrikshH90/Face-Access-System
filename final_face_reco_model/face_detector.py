import os
import json
import cv2
import numpy as np
from PIL import Image
from config import DATASET_DIR, MODEL_FILE, NAMES_MAP_FILE, CASCADE_FILE, CONFIDENCE_THRESHOLD

class FaceEngine:
    def __init__(self):
        # 1. Load Haar Cascade
        cascade_path = CASCADE_FILE
        if not os.path.exists(cascade_path):
            # Try parent directory
            parent_cascade = os.path.join(os.path.dirname(os.path.dirname(cascade_path)), "haarcascade_frontalface_default.xml")
            if os.path.exists(parent_cascade):
                cascade_path = parent_cascade
            else:
                cascade_path = cv2.data.haarcascades + "haarcascade_frontalface_default.xml"

        self.face_cascade = cv2.CascadeClassifier(cascade_path)
        if self.face_cascade.empty():
            print(f"[ERROR] Could not load face cascade from {cascade_path}")

        # 2. Create LBPH Recognizer
        self.recognizer = cv2.face.LBPHFaceRecognizer_create()
        self.is_trained = False
        self.names = {}
        
        self.load_model()

    def load_model(self):
        """Loads model file and names mapping if available."""
        # Try local or parent model
        model_to_load = None
        if os.path.exists(MODEL_FILE):
            model_to_load = MODEL_FILE
        else:
            parent_model = os.path.join(os.path.dirname(os.path.dirname(MODEL_FILE)), "trainer.yml")
            if os.path.exists(parent_model):
                model_to_load = parent_model

        if model_to_load:
            try:
                self.recognizer.read(model_to_load)
                self.is_trained = True
                print(f"[FACE ENGINE] Loaded trained model from {os.path.basename(model_to_load)}")
            except Exception as e:
                print(f"[FACE ENGINE ERROR] Could not read model: {e}")

        # Try local or parent names map
        names_to_load = None
        if os.path.exists(NAMES_MAP_FILE):
            names_to_load = NAMES_MAP_FILE
        else:
            parent_names = os.path.join(os.path.dirname(os.path.dirname(NAMES_MAP_FILE)), "names.json")
            if os.path.exists(parent_names):
                names_to_load = parent_names

        if names_to_load:
            try:
                with open(names_to_load, "r", encoding="utf-8") as f:
                    self.names = {int(k): v for k, v in json.load(f).items()}
                print(f"[FACE ENGINE] Loaded authorized users: {list(self.names.values())}")
            except Exception as e:
                print(f"[FACE ENGINE ERROR] Could not load names map: {e}")

    def detect_faces(self, frame):
        """Returns grayscale image and detected face coordinates [(x, y, w, h), ...]"""
        if frame is None:
            return None, []
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        faces = self.face_cascade.detectMultiScale(
            gray,
            scaleFactor=1.15,
            minNeighbors=5,
            minSize=(50, 50)
        )
        return gray, faces

    def predict(self, gray_frame, face_rect, threshold=CONFIDENCE_THRESHOLD):
        """
        Identifies a face rectangle.
        Returns: (person_name, is_authorized, confidence_score)
        Note: LBPH confidence is distance (lower score = higher match, 0 is exact match).
        """
        if not self.is_trained:
            return "Unknown", False, 999.0

        x, y, w, h = face_rect
        face_roi = gray_frame[y:y+h, x:x+w]
        
        # Normalize size and equalize lighting
        face_resized = cv2.resize(face_roi, (200, 200))
        face_equalized = cv2.equalizeHist(face_resized)

        user_id, confidence = self.recognizer.predict(face_equalized)

        if confidence < threshold:
            name = self.names.get(user_id, "Authorized Member")
            return name, True, confidence
        else:
            return "Unknown", False, confidence

    def train_from_dataset(self, dataset_folder=DATASET_DIR):
        """Trains the LBPH model on all photos in authorized_faces directory."""
        # Check if local folder or fallback to parent folder
        if not os.path.exists(dataset_folder) or len(os.listdir(dataset_folder)) == 0:
            parent_folder = os.path.join(os.path.dirname(os.path.dirname(dataset_folder)), "authorized_faces")
            if os.path.exists(parent_folder) and len(os.listdir(parent_folder)) > 0:
                dataset_folder = parent_folder

        if not os.path.exists(dataset_folder):
            return False, f"Folder '{dataset_folder}' not found."

        image_files = [
            os.path.join(dataset_folder, f) 
            for f in os.listdir(dataset_folder) 
            if f.lower().endswith(('.jpg', '.jpeg', '.png'))
        ]

        if not image_files:
            return False, f"No image files found in '{dataset_folder}'."

        face_samples = []
        ids = []
        name_to_id = {}
        curr_id = 1

        for img_path in image_files:
            filename = os.path.basename(img_path)
            base_name = os.path.splitext(filename)[0]

            # Extract name before '_' or number (e.g. 'Antriksh_1' -> 'Antriksh')
            if "_" in base_name:
                name = base_name.rsplit("_", 1)[0].capitalize()
            else:
                name = base_name.capitalize()

            if name not in name_to_id:
                name_to_id[name] = curr_id
                curr_id += 1

            user_id = name_to_id[name]

            try:
                pil_img = Image.open(img_path).convert('L')
                img_np = np.array(pil_img, 'uint8')

                faces = self.face_cascade.detectMultiScale(img_np, scaleFactor=1.1, minNeighbors=5)
                if len(faces) > 0:
                    fx, fy, fw, fh = faces[0]
                    cropped = img_np[fy:fy+fh, fx:fx+fw]
                else:
                    cropped = img_np

                resized = cv2.resize(cropped, (200, 200))
                equalized = cv2.equalizeHist(resized)

                face_samples.append(equalized)
                ids.append(user_id)
            except Exception as e:
                print(f"[SKIP] Could not process {filename}: {e}")

        if not face_samples:
            return False, "No valid faces could be extracted from dataset."

        # Train & save
        self.recognizer.train(face_samples, np.array(ids))
        self.recognizer.save(MODEL_FILE)
        self.is_trained = True

        id_to_name = {v: k for k, v in name_to_id.items()}
        self.names = id_to_name

        with open(NAMES_MAP_FILE, "w", encoding="utf-8") as f:
            json.dump(id_to_name, f, indent=4)

        return True, f"Successfully trained {len(id_to_name)} user(s): {', '.join(id_to_name.values())}"
