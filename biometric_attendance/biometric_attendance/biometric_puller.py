import frappe
from frappe.utils import now_datetime
from frappe.utils.password import get_decrypted_password
from zk import ZK


def sync_all_devices():
    devices = frappe.get_all(
        "Biometric Device",
        filters={"connection_type": "LAN Pull"},
        fields=["name", "ip_address", "port", "last_sync_time"],
    )

    for device in devices:
        try:
            sync_device(device)
            frappe.db.set_value(
                "Biometric Device", device.name, "connection_status", "Connected"
            )
            frappe.db.commit()
        except Exception:
            frappe.db.set_value(
                "Biometric Device", device.name, "connection_status", "Failed"
            )
            frappe.db.commit()
            frappe.log_error(
                title=f"Biometric sync failed: {device.name}",
                message=frappe.get_traceback(),
            )


def sync_device(device):
    if not device.ip_address:
        return

    # Password fieldtype is encrypted in the database — must decrypt explicitly
    raw_key = get_decrypted_password(
        "Biometric Device", device.name, "comm_key", raise_exception=False
    )
    try:
        comm_key = int(raw_key) if raw_key else 0
    except (TypeError, ValueError):
        comm_key = 0

    zk = ZK(device.ip_address, port=device.port or 4370, timeout=10, password=comm_key)
    conn = zk.connect()

    try:
        conn.disable_device()

        attendances = conn.get_attendance()

        new_count = 0
        for record in attendances:
            punch_time = record.timestamp

            if device.last_sync_time and punch_time <= device.last_sync_time:
                continue

            if frappe.db.exists(
                "Biometric Log",
                {
                    "biometric_user_id": record.user_id,
                    "device": device.name,
                    "punch_time": punch_time,
                },
            ):
                continue

            frappe.get_doc(
                {
                    "doctype": "Biometric Log",
                    "biometric_user_id": record.user_id,
                    "device": device.name,
                    "punch_time": punch_time,
                    "processed": 0,
                }
            ).insert(ignore_permissions=True)
            new_count += 1

        frappe.db.set_value(
            "Biometric Device", device.name, "last_sync_time", now_datetime()
        )
        frappe.db.commit()

        frappe.logger().info(
            f"[biometric_attendance] Synced {new_count} new punches from {device.name}"
        )

    finally:
        conn.enable_device()
        conn.disconnect()