import math
import time

import frappe
from frappe.utils import now_datetime, get_datetime, add_days
from frappe.utils.password import get_decrypted_password


def get_device_password(device_name):
    try:
        raw = get_decrypted_password("Biometric Device", device_name, "comm_key")
        return int(raw) if raw else 0
    except Exception:
        return 0


def _connect(device_doc, timeout=25):
    import zk
    from zk.exception import ZKErrorResponse, ZKNetworkError

    password = get_device_password(device_doc.name)

    attempts = [
        {"force_udp": False, "ommit_ping": True},
        {"force_udp": True, "ommit_ping": True},
        {"force_udp": False, "ommit_ping": False},
        {"force_udp": True, "ommit_ping": False},
    ]

    last_error = None
    for attempt_round in range(2):
        for opts in attempts:
            try:
                z = zk.ZK(
                    device_doc.ip_address,
                    port=device_doc.port or 4370,
                    timeout=timeout,
                    password=password,
                    **opts,
                )
                return z.connect()
            except (ZKErrorResponse, ZKNetworkError) as e:
                last_error = e
                time.sleep(1.5)
                continue
    raise last_error


@frappe.whitelist()
def test_connection(device_name):
    import zk
    from zk.exception import ZKErrorResponse, ZKNetworkError

    if not frappe.db.exists("Biometric Device", device_name):
        return {"success": False, "message": "Please save the record first."}

    device = frappe.get_doc("Biometric Device", device_name)
    password = get_device_password(device.name)

    attempts = [
        {"force_udp": False, "ommit_ping": True},
        {"force_udp": True, "ommit_ping": True},
        {"force_udp": False, "ommit_ping": False},
        {"force_udp": True, "ommit_ping": False},
    ]

    attempt_log = []

    for opts in attempts:
        label = f"TCP" if not opts["force_udp"] else "UDP"
        label += ", ommit_ping=" + str(opts["ommit_ping"])

        conn = None
        try:
            z = zk.ZK(device.ip_address, port=device.port or 4370, timeout=20, password=password, **opts)
            conn = z.connect()
            conn.enable_device()
            frappe.db.set_value("Biometric Device", device_name, "connection_status", "Connected")
            frappe.db.commit()
            attempt_log.append(f"✓ {label} — SUCCESS")
            return {
                "success": True,
                "message": "Connection successful\n\nAttempts:\n" + "\n".join(attempt_log),
            }
        except (ZKErrorResponse, ZKNetworkError) as e:
            attempt_log.append(f"✗ {label} — {type(e).__name__}: {e}")
        except Exception as e:
            attempt_log.append(f"✗ {label} — {type(e).__name__}: {e}")
        finally:
            if conn:
                try:
                    conn.disconnect()
                except Exception:
                    pass

    frappe.db.set_value("Biometric Device", device_name, "connection_status", "Failed")
    frappe.db.commit()

    detail = (
        f"IP: {device.ip_address}, Port: {device.port or 4370}, "
        f"Password set: {'Yes' if password else 'No (0/blank)'}\n\n"
        "Attempts tried:\n" + "\n".join(attempt_log)
    )
    return {"success": False, "message": detail}


def fetch_from_machine(device_doc):
    conn = _connect(device_doc, timeout=25)
    try:
        conn.disable_device()
        return conn.get_attendance()
    finally:
        conn.enable_device()
        conn.disconnect()


def filter_new_records(attendance_list, last_sync_time, fallback_days=3):
    if last_sync_time:
        cutoff = get_datetime(str(last_sync_time))
    else:
        cutoff = add_days(now_datetime(), -fallback_days)
    return [
        a for a in attendance_list
        if a.timestamp and get_datetime(str(a.timestamp)) > cutoff
    ]


def get_punch_type(punch_code):
    return {0: "IN", 1: "OUT", 4: "IN", 5: "OUT"}.get(punch_code, "IN")


@frappe.whitelist()
def sync_selected_devices(device_names, auto_process=0):
    import json

    if isinstance(device_names, str):
        device_names = json.loads(device_names)

    try:
        auto_process = int(auto_process)
    except (ValueError, TypeError):
        auto_process = 0

    NUM_BATCHES = 5
    COMMIT_EVERY = 50

    settings = frappe.get_single("Biometric Sync Settings")
    fallback_days = settings.default_fetch_days or 3
    sync_batch = now_datetime().strftime("%Y-%m-%d %H:%M:%S")

    results = []

    for device_name in device_names:
        if not frappe.db.exists("Biometric Device", device_name):
            results.append(
                {"machine_id": device_name, "machine": device_name, "status": "error", "error": "Device not found"}
            )
            continue

        device_doc = frappe.get_doc("Biometric Device", device_name)

        try:
            raw = fetch_from_machine(device_doc)
            filtered = filter_new_records(raw, device_doc.last_sync_time, fallback_days)
            total = len(filtered)

            batch_size = math.ceil(total / NUM_BATCHES) if total > 0 else 0

            all_invalid_ids = []
            batches_result = []

            for bn in range(1, NUM_BATCHES + 1):
                b_start = (bn - 1) * batch_size
                b_end = min(bn * batch_size, total)
                batch = filtered[b_start:b_end]
                b_size = len(batch)

                saved = 0
                already_exists = 0
                pending_commit = 0
                invalid_ids = []

                for record in batch:
                    punch_time = get_datetime(str(record.timestamp))
                    emp_id = str(record.user_id)

                    emp = frappe.db.get_value(
                        "Employee", {"biometric_user_id": emp_id}, ["name", "employee_name"], as_dict=True
                    )

                    if not emp:
                        if emp_id not in invalid_ids:
                            invalid_ids.append(emp_id)
                        if emp_id not in all_invalid_ids:
                            all_invalid_ids.append(emp_id)
                    else:
                        exists = frappe.db.exists(
                            "Biometric Log",
                            {"device": device_name, "biometric_user_id": emp_id, "punch_time": punch_time},
                        )
                        if exists:
                            already_exists += 1
                        else:
                            frappe.get_doc(
                                {
                                    "doctype": "Biometric Log",
                                    "device": device_name,
                                    "biometric_user_id": emp_id,
                                    "employee": emp.name,
                                    "punch_time": punch_time,
                                    "processed": 0,
                                    "sync_batch": sync_batch,
                                }
                            ).insert(ignore_permissions=True)
                            saved += 1
                            pending_commit += 1

                    if pending_commit >= COMMIT_EVERY:
                        frappe.db.commit()
                        pending_commit = 0

                if pending_commit > 0:
                    frappe.db.commit()

                batches_result.append(
                    {
                        "batch_num": bn,
                        "total_batches": NUM_BATCHES,
                        "batch_size": b_size,
                        "saved": saved,
                        "already_exists": already_exists,
                        "invalid_count": len(invalid_ids),
                        "invalid_ids": invalid_ids,
                    }
                )

            frappe.db.set_value(
                "Biometric Device",
                device_name,
                {"last_sync_time": now_datetime(), "connection_status": "Connected"},
            )
            frappe.db.commit()

            if auto_process:
                from biometric_attendance.biometric_attendance.attendance_builder import process_logs

                process_logs()

            results.append(
                {
                    "machine_id": device_name,
                    "machine": device_name,
                    "status": "ok",
                    "total": total,
                    "batches": batches_result,
                    "all_invalid_ids": all_invalid_ids,
                }
            )

        except Exception as e:
            frappe.db.set_value("Biometric Device", device_name, "connection_status", "Failed")
            frappe.db.commit()
            frappe.log_error(title=f"Biometric sync failed: {device_name}", message=frappe.get_traceback())
            results.append({"machine_id": device_name, "machine": device_name, "status": "error", "error": str(e)})

    return results


@frappe.whitelist()
def map_employees():
    unlinked = frappe.get_all(
        "Biometric Log",
        filters={"employee": ["is", "not set"], "processed": 0},
        fields=["name", "biometric_user_id"],
    )
    linked = 0
    for log in unlinked:
        emp = frappe.db.get_value("Employee", {"biometric_user_id": log.biometric_user_id}, "name")
        if emp:
            frappe.db.set_value("Biometric Log", log.name, "employee", emp)
            linked += 1
    frappe.db.commit()
    return {"linked": linked, "checked": len(unlinked)}


@frappe.whitelist()
def get_device_employees(device_name):
    try:
        if not frappe.db.exists("Biometric Device", device_name):
            return {"success": False, "message": "Device not found"}

        device_doc = frappe.get_doc("Biometric Device", device_name)
        conn = _connect(device_doc, timeout=25)
        try:
            conn.disable_device()
            users = conn.get_users()
        finally:
            conn.enable_device()
            conn.disconnect()

        result = []
        for u in users:
            device_id = str(u.user_id)
            emp = frappe.db.get_value(
                "Employee", {"biometric_user_id": device_id}, ["name", "employee_name"], as_dict=True
            )
            result.append(
                {
                    "device_id": device_id,
                    "device_name": u.name or "",
                    "employee": emp.name if emp else None,
                    "employee_name": emp.employee_name if emp else None,
                    "is_mapped": bool(emp),
                }
            )

        result.sort(key=lambda x: (not x["is_mapped"], x["device_id"]))
        return {"success": True, "users": result, "total": len(result)}

    except Exception as e:
        return {"success": False, "message": str(e)}


def sync_all_devices():
    device_names = frappe.get_all(
        "Biometric Device", filters={"connection_type": "LAN Pull"}, pluck="name"
    )
    if device_names:
        settings = frappe.get_single("Biometric Sync Settings")
        sync_selected_devices(device_names, auto_process=settings.auto_process_to_checkin or 0)


@frappe.whitelist()
def bulk_create_employees(users_json, shift_type=None, source_device=None):
    """Creates Employee records from the 'Show Device Users' list for
    whichever device IDs aren't already mapped. Expects a JSON list of
    {"device_id": ..., "device_name": ...} dicts. source_device is the
    Biometric Device record name these users came from."""
    import json

    if isinstance(users_json, str):
        users = json.loads(users_json)
    else:
        users = users_json

    created, skipped, failed = 0, 0, []

    for u in users:
        device_id = str(u.get("device_id") or "").strip()
        name_on_device = str(u.get("device_name") or "").strip()

        if not device_id:
            continue

        if frappe.db.exists("Employee", {"biometric_user_id": device_id}):
            skipped += 1
            continue

        employee_name = name_on_device.title() if name_on_device else f"Employee {device_id}"

        if frappe.db.exists("Employee", {"employee_name": employee_name}):
            employee_name = f"{employee_name} ({device_id})"

        try:
            frappe.get_doc(
                {
                    "doctype": "Employee",
                    "employee_name": employee_name,
                    "biometric_user_id": device_id,
                    "shift_type": shift_type,
                    "biometric_device": source_device,
                    "status": "Active",
                }
            ).insert(ignore_permissions=True)
            created += 1
        except Exception as e:
            failed.append({"device_id": device_id, "name": name_on_device, "error": str(e)})

    frappe.db.commit()
    return {"created": created, "skipped": skipped, "failed": failed}




@frappe.whitelist()
def process_device_logs(device_name):
    from biometric_attendance.biometric_attendance.attendance_builder import process_logs

    process_logs(device=device_name)

    unprocessed_count = frappe.db.count(
        "Biometric Log", {"device": device_name, "processed": 0}
    )
    total_count = frappe.db.count("Biometric Log", {"device": device_name})

    return {
        "message": f"Processed logs for {device_name}. "
        f"{total_count - unprocessed_count} of {total_count} logs now linked to Attendance."
    }
