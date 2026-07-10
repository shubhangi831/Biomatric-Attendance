import frappe
from frappe.utils import get_datetime


@frappe.whitelist(allow_guest=True)
def receive_punch(
    device_name=None,
    biometric_user_id=None,
    punch_time=None,
    **kwargs,
):
    if not (device_name and biometric_user_id and punch_time):
        frappe.local.response["http_status_code"] = 400
    return {"status": "error", "message": "Missing required fields"}

    if not frappe.db.exists("Biometric Device", device_name):
        frappe.local.response["http_status_code"] = 404
    return {"status": "error", "message": f"Unknown device: {device_name}"}

    try:
        frappe.get_doc(
            {
                "doctype": "Biometric Log",
                "biometric_user_id": biometric_user_id,
                "device": device_name,
                "punch_time": get_datetime(punch_time),
                "processed": 0,
            }
        ).insert(ignore_permissions=True)
    frappe.db.commit()
    return {"status": "ok"}

    except Exception:
        frappe.log_error(
        title="Biometric push failed", message=frappe.get_traceback()
        )
        frappe.local.response["http_status_code"] = 500
    return {"status": "error", "message": "Internal error, check error log"}
