from face_engine import FaceEngine

if __name__ == "__main__":
    print("\n=======================================================")
    print(" VOLTEX FACE ACCESS CONTROL - MODEL TRAINING")
    print("=======================================================\n")
    
    engine = FaceEngine()
    success, message = engine.train()
    
    if success:
        print(f"[SUCCESS] {message}")
        print("[INFO] Model saved to 'trainer.yml' and name mappings saved to 'names.json'.")
    else:
        print(f"[ERROR] Training failed: {message}")
