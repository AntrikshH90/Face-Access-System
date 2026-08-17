import os
import time
import json
from datetime import datetime
import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter

LOG_FILE_EXCEL = "access_logs.xlsx"
LOG_FILE_JSON = "access_logs.json"
SNAPSHOT_DIR = "snapshots"

# Ensure snapshot directory exists
if not os.path.exists(SNAPSHOT_DIR):
    os.makedirs(SNAPSHOT_DIR)

class AccessLogger:
    def __init__(self, excel_path=LOG_FILE_EXCEL, json_path=LOG_FILE_JSON, debounce_seconds=5):
        self.excel_path = excel_path
        self.json_path = json_path
        self.debounce_seconds = debounce_seconds
        self.last_log_times = {}  # {user_name: timestamp}
        self.init_excel_file()
        self.init_json_file()

    def init_excel_file(self):
        if not os.path.exists(self.excel_path):
            wb = openpyxl.Workbook()
            ws = wb.active
            ws.title = "Access Logs"

            # Header design
            headers = ["Log ID", "Date", "Time (12-Hr)", "Person Name", "Event Type", "Access Status", "Confidence Score", "Snapshot Path"]
            ws.append(headers)

            # Style header row
            header_fill = PatternFill(start_color="1E293B", end_color="1E293B", fill_type="solid")
            header_font = Font(name="Segoe UI", size=11, bold=True, color="FFFFFF")
            header_alignment = Alignment(horizontal="center", vertical="center")
            
            thin_border = Border(
                left=Side(style='thin', color='334155'),
                right=Side(style='thin', color='334155'),
                top=Side(style='thin', color='334155'),
                bottom=Side(style='thin', color='334155')
            )

            for col_num, header in enumerate(headers, 1):
                cell = ws.cell(row=1, column=col_num)
                cell.fill = header_fill
                cell.font = header_font
                cell.alignment = header_alignment
                cell.border = thin_border

            ws.row_dimensions[1].height = 28
            wb.save(self.excel_path)

    def init_json_file(self):
        if not os.path.exists(self.json_path):
            with open(self.json_path, "w") as f:
                json.dump([], f)

    def should_log(self, name, status):
        """Debounce mechanism: prevent logging the exact same person & status repeatedly within debounce_seconds."""
        current_time = time.time()
        key = f"{name}_{status}"
        if key in self.last_log_times:
            if (current_time - self.last_log_times[key]) < self.debounce_seconds:
                return False
        self.last_log_times[key] = current_time
        return True

    def log_entry(self, name, status="GRANTED", event_type="ENTRY", confidence=0, snapshot_img=None):
        """
        Logs an access event.
        - status: 'GRANTED' or 'DENIED'
        - event_type: 'ENTRY', 'EXIT', or 'UNAUTHORIZED_ATTEMPT'
        """
        if not self.should_log(name, status):
            return None

        now = datetime.now()
        date_str = now.strftime("%Y-%m-%d")
        time_12hr_str = now.strftime("%I:%M:%S %p")  # 12-hour format with AM/PM e.g. 01:15:30 PM

        # Save snapshot if provided
        snapshot_filename = ""
        if snapshot_img is not None:
            try:
                import cv2
                snap_name = f"snap_{now.strftime('%Y%m%d_%H%M%S')}_{name.replace(' ', '_')}.jpg"
                snapshot_filename = os.path.join(SNAPSHOT_DIR, snap_name)
                cv2.imwrite(snapshot_filename, snapshot_img)
            except Exception as e:
                print(f"[LOGGER] Error saving snapshot: {e}")

        # JSON record
        log_entry_dict = {
            "id": int(time.time() * 1000),
            "date": date_str,
            "time": time_12hr_str,
            "timestamp_iso": now.isoformat(),
            "name": name,
            "event_type": event_type,
            "status": status,
            "confidence": round(float(confidence), 1),
            "snapshot": snapshot_filename
        }

        # Read & update JSON file
        try:
            logs = []
            if os.path.exists(self.json_path):
                with open(self.json_path, "r") as f:
                    logs = json.load(f)
            logs.insert(0, log_entry_dict)  # latest first
            with open(self.json_path, "w") as f:
                json.dump(logs, f, indent=2)
        except Exception as e:
            print(f"[LOGGER] Error updating JSON log: {e}")

        # Update Excel file
        try:
            wb = openpyxl.load_workbook(self.excel_path)
            ws = wb.active

            row_id = ws.max_row
            row_data = [
                row_id,
                date_str,
                time_12hr_str,
                name,
                event_type,
                status,
                round(float(confidence), 1),
                snapshot_filename
            ]

            ws.append(row_data)
            current_row = ws.max_row

            # Apply row styling based on status
            status_fill = PatternFill(start_color="DCFCE7", end_color="DCFCE7", fill_type="solid") if status == "GRANTED" \
                else PatternFill(start_color="FEE2E2", end_color="FEE2E2", fill_type="solid")
            
            status_font = Font(name="Segoe UI", size=10, bold=True, color="166534" if status == "GRANTED" else "991B1B")
            default_font = Font(name="Segoe UI", size=10, color="0F172A")

            thin_border = Border(
                left=Side(style='thin', color='E2E8F0'),
                right=Side(style='thin', color='E2E8F0'),
                top=Side(style='thin', color='E2E8F0'),
                bottom=Side(style='thin', color='E2E8F0')
            )

            for col_idx in range(1, len(row_data) + 1):
                cell = ws.cell(row=current_row, column=col_idx)
                cell.alignment = Alignment(horizontal="center" if col_idx != 4 else "left", vertical="center")
                cell.border = thin_border

                if col_idx == 6:  # Status column
                    cell.fill = status_fill
                    cell.font = status_font
                else:
                    cell.font = default_font

            # Auto-fit column widths
            for col in ws.columns:
                max_len = max(len(str(cell.value or '')) for cell in col)
                col_letter = get_column_letter(col[0].column)
                ws.column_dimensions[col_letter].width = max(max_len + 4, 12)

            ws.row_dimensions[current_row].height = 22
            wb.save(self.excel_path)
        except Exception as e:
            print(f"[LOGGER] Error updating Excel log: {e}")

        print(f"[LOGGER] Event Recorded: {name} | {status} | {time_12hr_str}")
        return log_entry_dict

    def get_logs(self, search="", status_filter="ALL", limit=100):
        """Fetch filtered access logs from JSON store."""
        try:
            if not os.path.exists(self.json_path):
                return []
            with open(self.json_path, "r") as f:
                logs = json.load(f)

            filtered = []
            search_lower = search.lower().strip()

            for entry in logs:
                if status_filter != "ALL" and entry.get("status") != status_filter:
                    continue
                if search_lower:
                    name_match = search_lower in entry.get("name", "").lower()
                    date_match = search_lower in entry.get("date", "").lower()
                    event_match = search_lower in entry.get("event_type", "").lower()
                    if not (name_match or date_match or event_match):
                        continue
                filtered.append(entry)

            return filtered[:limit]
        except Exception as e:
            print(f"[LOGGER] Error reading logs: {e}")
            return []

    def get_stats(self):
        """Get summary statistics for dashboard metrics."""
        logs = self.get_logs(limit=1000)
        today_str = datetime.now().strftime("%Y-%m-%d")

        today_logs = [l for l in logs if l.get("date") == today_str]
        granted_count = sum(1 for l in today_logs if l.get("status") == "GRANTED")
        denied_count = sum(1 for l in today_logs if l.get("status") == "DENIED")

        return {
            "total_today": len(today_logs),
            "granted_today": granted_count,
            "denied_today": denied_count,
            "total_all_time": len(logs)
        }

# Shared singleton instance
logger_instance = AccessLogger()
