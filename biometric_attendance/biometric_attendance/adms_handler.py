import frappe
from frappe.utils import get_datetime


def handle_cdata():
    request = frappe.local.request
    # DEBUG: log everything the device sends, so we can see if photos/OPERLOG arrive
    print(
        f"[ADMS DEBUG] path={request.path} | args={dict(request.args)} | "
        f"content_type={request.content_type} | content_length={request.content_length}",
        flush=True,
    )
    
    device_serial = frappe.local.form_dict.get("SN") or request.args.get("SN")

    # device_name = frappe.db.get_value("Biometric Device", {"device_name": device_serial}, "name")
    # if not device_name:
    #     device_name = frappe.db.get_value("Biometric Device", {"ip_address": ["is", "set"]}, "name")
    device_name = frappe.db.get_value("Biometric Device", {"serial_number": device_serial}, "name")
    if not device_name:
        device_name = frappe.db.get_value("Biometric Device", {"device_name": device_serial}, "name")
    

    if request.method == "GET":
        frappe.local.response["type"] = "text"
        frappe.local.response["message"] = "OK"
        return

    if request.method == "POST":
        raw_body = request.get_data(as_text=True)
        # DEBUG: peek at what table this POST is for, and body size
        table_param = request.args.get("table", "unknown")
        print(
            f"[ADMS DEBUG] POST table={table_param} | body_length={len(raw_body) if raw_body else 0} | "
            f"body_sample={raw_body[:200] if raw_body else 'EMPTY'}",
            flush=True,
        )
        
        saved = 0

        if raw_body:
            for line in raw_body.strip().splitlines():
                parts = line.strip().split("\t")
                if len(parts) < 2:
                    parts = line.strip().split()
                if len(parts) < 2:
                    continue

                device_user_id = parts[0].strip()
                punch_time_raw = parts[1].strip()

                try:
                    punch_time = get_datetime(punch_time_raw)
                except Exception:
                    continue

                if frappe.db.exists("Biometric Log", {"biometric_user_id": device_user_id, "punch_time": punch_time}):
                    continue

                employee = frappe.db.get_value("Employee", {"biometric_user_id": device_user_id}, "name")

                frappe.get_doc({
                    "doctype": "Biometric Log",
                    "biometric_user_id": device_user_id,
                    "employee": employee,
                    "device": device_name,
                    "punch_time": punch_time,
                    "processed": 0,
                }).insert(ignore_permissions=True)
                saved += 1

        frappe.db.commit()

        if device_name:
            frappe.db.set_value("Biometric Device", device_name, "connection_status", "Connected")
            frappe.db.commit()

        frappe.logger().info("[ADMS] Saved " + str(saved) + " punches from device " + str(device_serial))

        frappe.local.response["type"] = "text"
        frappe.local.response["message"] = "OK"
        return


def handle_getrequest():
    frappe.local.response["type"] = "text"
    frappe.local.response["message"] = "OK"