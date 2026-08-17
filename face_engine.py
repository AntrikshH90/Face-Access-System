import cv2
import os
import json
import numpy as np
from PIL import Image

class FaceEngine:
    def __init__(self, dataset_dir="authorized_faces", cascade_path="haarcascade_frontalface_default.xml", model_path="trainer.yml", names_path="names.json"):
        self.dataset_dir = dataset_dir
        self.cascade_path = cascade_path
        self.model_path = model_path
        self.names_path = names_path

        # Create dataset directory if needed
        if not os.path.exists(self.dataset_dir):
            os.makedirs(self.dataset_dir)

        # Load Cascade Classifier
        self.face_cascade = cv2.CascadeClassifier(self.cascade_path)
        if self.face_cascade.empty():
            print(f"[FACE ENGINE ERROR] Cascade file not found at {self.cascade_path}")

        # Load LBPH Recognizer
        self.recognizer = cv2.face.LBPHFaceRecognizer_create()
        self.is_trained = False
        self.names = {}
        self.load_model()

    def load_model(self):
        if os.path.exists(self.model_path):
            try:
                self.recognizer.read(self.model_path)
                self.is_trained = True
                print(f"[FACE ENGINE] Model loaded successfully from {self.model_path}")
            except Exception as e:
                print(f"[FACE ENGINE ERROR] Failed to load model: {e}")

        if os.path.exists(self.names_path):
            try:
                with open(self.names_path, "r") as f:
                    self.names = {int(k): v for k, v in json.load(f).items()}
                print(f"[FACE ENGINE] Names map loaded: {self.names}")
            except Exception as e:
                print(f"[FACE ENGINE ERROR] Failed to load names mapping: {e}")

    def detect_faces(self, frame):
        """Returns grayscale image and list of face bounding boxes (x, y, w, h)."""
        if frame is None:
            return None, []
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        faces = self.face_cascade.detectMultiScale(gray, scaleFactor=1.1, minNeighbors=5, minSize=(30, 30))
        return gray, faces

    def predict(self, gray_frame, face_rect, confidence_threshold=75):
        """
        Predicts face identity.
        Returns (user_name, is_authorized, confidence_distance)
        LBPH confidence is distance score: LOWER value = HIGHER match (0 is exact).
        """
        if not self.is_trained:
            return "Unknown (Untrained)", False, 999.0

        (x, y, w, h) = face_rect
        face_roi = gray_frame[y:y+h, x:x+w]
        face_resized = cv2.resize(face_roi, (200, 200))
        face_equalized = cv2.equalizeHist(face_resized)

        user_id, confidence = self.recognizer.predict(face_equalized)

        if confidence < confidence_threshold:
            name = self.names.get(user_id, "Authorized User")
            return name, True, confidence
        else:
            return "Unknown", False, confidence

    def train(self):
        """Trains LBPH recognizer on images inside dataset_dir."""
        valid_extensions = ('.jpg', '.jpeg', '.png')
        if not os.path.exists(self.dataset_dir):
            return False, "Dataset directory missing"

        image_paths = [os.path.join(self.dataset_dir, f) for f in os.listdir(self.dataset_dir) if f.lower().endswith(valid_extensions)]
        
        if len(image_paths) == 0:
            return False, f"No images found in {self.dataset_dir}"

        face_samples = []
        ids = []
        name_to_id = {}
        current_id = 1

        for image_path in image_paths:
            filename = os.path.basename(image_path)
            base_name = os.path.splitext(filename)[0]

            if "_" in base_name:
                name_part = base_name.rsplit("_", 1)[0]
                name = name_part.strip().capitalize()
            else:
                name = base_name.strip().capitalize()

            if name not in name_to_id:
                name_to_id[name] = current_id
                current_id += 1

            user_id = name_to_id[name]

            try:
                PIL_img = Image.open(image_path).convert('L')
                img_numpy = np.array(PIL_img, 'uint8')

                h, w = img_numpy.shape
                if abs(h - w) < 30 and max(h, w) < 300:
                    face_cropped = img_numpy
                else:
                    faces = self.face_cascade.detectMultiScale(img_numpy, scaleFactor=1.1, minNeighbors=5)
                    if len(faces) > 0:
                        (fx, fy, fw, fh) = faces[0]
                        face_cropped = img_numpy[fy:fy+fh, fx:fx+fw]
                    else:
                        face_cropped = img_numpy

                face_resized = cv2.resize(face_cropped, (200, 200))
                face_equalized = cv2.equalizeHist(face_resized)

                face_samples.append(face_equalized)
                ids.append(user_id)
            except Exception as e:
                print(f"[TRAIN ERROR] Failed to process {image_path}: {e}")

        if len(face_samples) == 0:
            return False, "Failed to extract valid face samples"

        # Train model
        self.recognizer.train(face_samples, np.array(ids))
        self.recognizer.save(self.model_path)
        self.is_trained = True

        id_to_name = {v: k for k, v in name_to_id.items()}
        self.names = id_to_name

        with open(self.names_path, "w") as f:
            json.dump(id_to_name, f)

        print(f"[FACE ENGINE] Training complete! {len(id_to_name)} users trained.")
        return True, f"Trained {len(id_to_name)} user(s): {', '.join(id_to_name.values())}"

    def get_users_info(self):
        """Returns list of enrolled users and their image count."""
        users = {}
        if not os.path.exists(self.dataset_dir):
            return []

        for f in os.listdir(self.dataset_dir):
            if f.lower().endswith(('.jpg', '.jpeg', '.png')):
                base_name = os.path.splitext(f)[0]
                name = base_name.rsplit("_", 1)[0].capitalize() if "_" in base_name else base_name.capitalize()
                users[name] = users.get(name, 0) + 1

        result = []
        for name, count in users.items():
            result.append({"name": name, "images_count": count})
        return result
