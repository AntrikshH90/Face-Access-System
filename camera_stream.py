import cv2
import time
import threading
import requests
import numpy as np

class CameraStream:
    def __init__(self, source=0, esp32_ip="", esp32_relay_url=""):
        self.source = source  # 0 for webcam, or URL string for ESP32-CAM
        self.esp32_ip = esp32_ip
        self.esp32_relay_url = esp32_relay_url
        self.cap = None
        self.frame = None
        self.is_running = False
        self.lock = threading.Lock()
        self.is_esp32 = False
        self.last_relay_trigger = 0
        self.relay_cooldown = 3  # seconds between relay triggers

    def start(self):
        if self.is_running:
            return
        self.is_running = True
        self._init_capture()
        self.thread = threading.Thread(target=self._update, daemon=True)
        self.thread.start()

    def _init_capture(self):
        if self.cap is not None:
            self.cap.release()

        # Check if source is ESP32 IP or URL
        if isinstance(self.source, str) and self.source.strip():
            src_str = self.source.strip()
            if not src_str.startswith("http://") and not src_str.startswith("https://"):
                src_str = f"http://{src_str}:81/stream"
            print(f"[CAMERA] Attempting connection to ESP32-CAM at: {src_str}")
            self.cap = cv2.VideoCapture(src_str)
            self.is_esp32 = True
        else:
            print("[CAMERA] Initializing local webcam (Device 0)...")
            self.cap = cv2.VideoCapture(0)
            self.is_esp32 = False

        if not self.cap.isOpened():
            print("[CAMERA WARNING] Could not open camera source. Falling back to webcam 0...")
            if self.is_esp32:
                self.cap = cv2.VideoCapture(0)
                self.is_esp32 = False

    def set_source(self, source, esp32_ip=""):
        with self.lock:
            self.source = source
            if esp32_ip:
                self.esp32_ip = esp32_ip
            self._init_capture()

    def _update(self):
        retry_delay = 2
        while self.is_running:
            if self.cap is None or not self.cap.isOpened():
                time.sleep(retry_delay)
                self._init_capture()
                continue

            ret, frame = self.cap.read()
            if ret and frame is not None:
                with self.lock:
                    self.frame = frame
            else:
                # If stream disconnected or frame empty
                time.sleep(0.05)

    def get_frame(self):
        with self.lock:
            if self.frame is not None:
                return self.frame.copy()
            return None

    def trigger_relay(self):
        """Sends an HTTP unlock signal to ESP32-CAM if relay URL or IP is configured."""
        now = time.time()
        if (now - self.last_relay_trigger) < self.relay_cooldown:
            return  # Prevent spamming relay

        self.last_relay_trigger = now

        target_url = self.esp32_relay_url.strip()
        if not target_url and self.esp32_ip.strip():
            ip = self.esp32_ip.strip().replace("http://", "").replace("https://", "").split(":")[0].split("/")[0]
            target_url = f"http://{ip}/control?var=relay&val=1"

        if target_url:
            def _send_request():
                try:
                    print(f"[RELAY] Sending trigger request to: {target_url}")
                    resp = requests.get(target_url, timeout=3)
                    print(f"[RELAY] Response: {resp.status_code}")
                except Exception as e:
                    print(f"[RELAY ERROR] Could not reach ESP32 relay: {e}")

            threading.Thread(target=_send_request, daemon=True).start()
        else:
            print("[RELAY SIMULATED] Gate Relay Triggered (No ESP32 IP specified - Virtual Gate Opened)")

    def stop(self):
        self.is_running = False
        if self.cap:
            self.cap.release()
