import time
import threading
import requests
from config import ESP32_RELAY_TRIGGER_URL, GATE_UNLOCK_DURATION

class GateController:
    def __init__(self, relay_url=ESP32_RELAY_TRIGGER_URL, unlock_duration=GATE_UNLOCK_DURATION):
        self.relay_url = relay_url.strip()
        self.unlock_duration = unlock_duration
        self.unlocked_until = 0
        self.last_trigger_time = 0
        self.lock = threading.Lock()

    def is_unlocked(self):
        """Returns True if gate is currently in unlocked countdown window."""
        return time.time() < self.unlocked_until

    def unlock_gate(self):
        """
        Triggers the door relay. 
        Runs the HTTP request in a background thread so camera feed never lags.
        """
        now = time.time()
        
        # Debounce trigger within unlock window
        if now < self.unlocked_until:
            return

        with self.lock:
            self.unlocked_until = now + self.unlock_duration
            self.last_trigger_time = now

        if self.relay_url:
            def _send_http_request():
                try:
                    print(f"[GATE] Sending unlock signal to ESP32: {self.relay_url}")
                    resp = requests.get(self.relay_url, timeout=2.5)
                    print(f"[GATE] ESP32 Relay Responded: HTTP {resp.status_code}")
                except Exception as e:
                    print(f"[GATE ERROR] Could not trigger ESP32 relay: {e}")

            # Fire request in background
            threading.Thread(target=_send_http_request, daemon=True).start()
        else:
            print("[GATE SIMULATION] Door unlocked for 5 seconds (Virtual Gate Opened - Set URL in config.py)")
