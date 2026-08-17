import os
import time
import json
import csv
from datetime import datetime
import cv2
from config import (
    LOGS_CSV, 
    LOGS_JSON, 
    SNAPSHOTS_DIR, 
    DOOR_CLEAR_RESET_SECONDS, 
    SAME_PERSON_COOLDOWN_SECONDS
)

class SmartAccessLogger:
    def __init__(self):
        # Session state tracking
        self.session_active = False
        self.current_session_authorized = set()
        self.current_session_unknown_count = 0
        self.last_face_seen_time = 0
        self.session_start_time = 0
        self.last_logged_time = 0
        
        # Jitter filter: require face to be seen across multiple frames
        self.pending_detections = {}  # {name: consecutive_count}
        self.pending_unknown_count = 0
        self.stability_threshold = 3  # Must appear for 3 frames before triggering log

        # Ensure snapshot directory exists
        if not os.path.exists(SNAPSHOTS_DIR):
            os.makedirs(SNAPSHOTS_DIR)

        self._init_csv()

    def _init_csv(self):
        """Creates the CSV file with clean headers if it does not exist."""
        if not os.path.exists(LOGS_CSV):
            with open(LOGS_CSV, mode='w', newline='', encoding='utf-8') as f:
                writer = csv.writer(f)
                writer.writerow(["Date", "Time", "Status", "Summary", "Authorized People", "Unknown Count", "Snapshot"])

    def create_natural_summary(self, authorized_names, unknown_count, formatted_time):
        """
        Creates a natural, human-like sentence describing who arrived.
        Examples:
          - 'Antriksh entered alone at 02:19 PM'
          - 'Antriksh came with Ayush at 02:19 PM'
          - 'Antriksh came with 1 guest (unknown) at 02:19 PM'
          - 'Antriksh came with Ayush and 2 guests at 02:19 PM'
          - '1 Unknown person attempted access at 02:19 PM'
        """
        if not authorized_names:
            if unknown_count <= 1:
                return f"1 Unknown person attempted access at {formatted_time}"
            else:
                return f"{unknown_count} Unknown persons attempted access at {formatted_time}"

        lead = authorized_names[0]
        others = authorized_names[1:]

        # Case: Single authorized person, no guests
        if not others and unknown_count == 0:
            return f"{lead} entered alone at {formatted_time}"

        # Case: Authorized person with companions
        companions = []
        if others:
            companions.extend(others)

        if unknown_count == 1:
            companions.append("1 guest (unknown)")
        elif unknown_count > 1:
            companions.append(f"{unknown_count} guests (unknown)")

        if len(companions) == 1:
            companion_text = companions[0]
        elif len(companions) == 2:
            companion_text = f"{companions[0]} and {companions[1]}"
        else:
            companion_text = ", ".join(companions[:-1]) + f", and {companions[-1]}"

        return f"{lead} came with {companion_text} at {formatted_time}"

    def update_presence(self, detected_authorized, unknown_count, frame=None):
        """
        Core session engine:
        - Only logs once when people arrive at the door.
        - Ignores standing people so CSV is not flooded.
        - Automatically resets session after everyone walks away.
        """
        now = time.time()
        has_any_face = (len(detected_authorized) > 0 or unknown_count > 0)

        # 1. If NO ONE is in front of the camera, check if session should close
        if not has_any_face:
            if self.session_active and (now - self.last_face_seen_time) > DOOR_CLEAR_RESET_SECONDS:
                # Door area has been completely clear for 4+ seconds -> Reset session!
                self.session_active = False
                self.current_session_authorized.clear()
                self.current_session_unknown_count = 0
                self.pending_detections.clear()
            return None

        # Update last seen timestamp
        self.last_face_seen_time = now

        # Convert detected list to clean unique set (case-insensitive deduplication)
        current_authorized_set = set(name.strip().capitalize() for name in detected_authorized)

        # 2. Check if this is a genuinely NEW event
        should_record = False

        if not self.session_active:
            # New person/group just walked up to the door
            should_record = True
        else:
            # Session is already active (person is standing there).
            # Check if a NEW authorized person joined the group (e.g. Ayush arrived next to Antriksh)
            new_members = current_authorized_set - self.current_session_authorized
            if new_members:
                should_record = True
            elif (now - self.last_logged_time) > SAME_PERSON_COOLDOWN_SECONDS:
                # Safety fallback: Only if standing for > 30 seconds continuously
                should_record = True

        if not should_record:
            # Person is still standing there -> Do NOT write duplicate entry!
            return None

        # 3. Perform the single clean log entry
        self.session_active = True
        self.current_session_authorized.update(current_authorized_set)
        self.current_session_unknown_count = unknown_count
        self.last_logged_time = now

        return self._write_log(list(current_authorized_set), unknown_count, frame)

    def _write_log(self, authorized_names, unknown_count, frame):
        """Writes the actual entry to CSV, JSON, and saves snapshot."""
        now = datetime.now()
        date_str = now.strftime("%Y-%m-%d")
        time_str = now.strftime("%I:%M %p")
        time_file_str = now.strftime("%H%M%S")

        status = "ACCESS GRANTED" if len(authorized_names) > 0 else "ACCESS DENIED"
        summary = self.create_natural_summary(authorized_names, unknown_count, time_str)

        # Save snapshot
        snapshot_filename = ""
        if frame is not None:
            snapshot_filename = f"{date_str}_{time_file_str}_{status.replace(' ', '_').lower()}.jpg"
            snapshot_path = os.path.join(SNAPSHOTS_DIR, snapshot_filename)
            cv2.imwrite(snapshot_path, frame)

        # 1. Append to CSV
        with open(LOGS_CSV, mode='a', newline='', encoding='utf-8') as f:
            writer = csv.writer(f)
            writer.writerow([
                date_str,
                time_str,
                status,
                summary,
                ", ".join(authorized_names) if authorized_names else "None",
                unknown_count,
                snapshot_filename
            ])

        # 2. Append to JSON
        log_entry = {
            "timestamp": now.isoformat(),
            "date": date_str,
            "time": time_str,
            "status": status,
            "summary": summary,
            "authorized_members": authorized_names,
            "unknown_count": unknown_count,
            "snapshot": snapshot_filename
        }

        history = []
        if os.path.exists(LOGS_JSON):
            try:
                with open(LOGS_JSON, 'r', encoding='utf-8') as f:
                    history = json.load(f)
            except Exception:
                history = []

        history.insert(0, log_entry)
        with open(LOGS_JSON, 'w', encoding='utf-8') as f:
            json.dump(history, f, indent=4)

        print(f"\n[VOLTIX LOG] {status} | {summary}")
        return summary
