import frappe
from frappe.utils import getdate, get_datetime, nowdate


# def process_logs():
# 	logs = frappe.get_all(
# 		"Biometric Log",
# 		filters={"processed": 0},
# 		fields=["name", "employee", "punch_time", "biometric_user_id"],
def process_logs(device=None):
	filters = {"processed": 0}
	if device:
		filters["device"] = device
	logs = frappe.get_all(
		"Biometric Log",
		filters=filters,
		fields=["name", "employee", "punch_time", "biometric_user_id"],
	)

	if not logs:
		return

	for log in logs:
		if not log.employee:
			employee = frappe.db.get_value(
				"Employee",
				{"biometric_user_id": log.biometric_user_id, "status": "Active"},
				"name",
			)
			if employee:
				log.employee = employee
				frappe.db.set_value("Biometric Log", log.name, "employee", employee)

	groups = {}
	log_names_to_mark_processed = []

	for log in logs:
		if not log.employee:
			continue
		date_key = getdate(log.punch_time)
		groups.setdefault((log.employee, date_key), []).append(get_datetime(log.punch_time))
		log_names_to_mark_processed.append(log.name)

	for (employee, date_key), punch_times in groups.items():
		build_attendance_for_day(employee, date_key, punch_times)

	for name in log_names_to_mark_processed:
		frappe.db.set_value("Biometric Log", name, "processed", 1)

	frappe.db.commit()


def build_attendance_for_day(employee, date_key, punch_times):
	existing_name = frappe.db.exists(
		"Attendance", {"employee": employee, "attendance_date": date_key}
	)

	all_times = list(punch_times)

	if existing_name:
		existing = frappe.get_doc("Attendance", existing_name)
		if existing.in_time:
			all_times.append(get_datetime(existing.in_time))
		if existing.out_time:
			all_times.append(get_datetime(existing.out_time))

	unique_times = sorted(set(all_times))
	in_time = unique_times[0]

	if len(unique_times) > 1:
		out_time = unique_times[-1]
		working_hours = round((out_time - in_time).total_seconds() / 3600, 2)
	else:
		# Only one punch found for the whole day — most likely the employee
		# forgot to punch the other side (in or out). Don't fabricate an
		# out_time equal to in_time; leave it blank and don't penalize them
		# with a Half Day just because working_hours computes to 0.
		out_time = None
		working_hours = 0

	emp_doc = frappe.get_doc("Employee", employee)
	shift = frappe.get_doc("Shift Type", emp_doc.shift_type) if emp_doc.shift_type else None

	if out_time is None:
		status = compute_status_single_punch(in_time, shift)
	else:
		status = compute_status(in_time, working_hours, shift)

	if existing_name:
		doc = frappe.get_doc("Attendance", existing_name)
		doc.in_time = in_time
		doc.out_time = out_time
		doc.working_hours = working_hours
		doc.status = status
		doc.shift_type = emp_doc.shift_type
		doc.save(ignore_permissions=True)
	else:
		frappe.get_doc(
			{
				"doctype": "Attendance",
				"employee": employee,
				"attendance_date": date_key,
				"shift_type": emp_doc.shift_type,
				"in_time": in_time,
				"out_time": out_time,
				"working_hours": working_hours,
				"status": status,
			}
		).insert(ignore_permissions=True)


def compute_status_single_punch(in_time, shift):
	"""Only one punch that day — give benefit of the doubt: Present unless
	the single punch itself is very late (in which case Half Day)."""
	if shift:
		start_seconds = shift.start_time.total_seconds()
		cutoff_minutes = int(start_seconds // 60)
		cutoff_minutes += shift.grace_period_minutes or 0
	else:
		cutoff_minutes = 11 * 60

	in_minutes = in_time.hour * 60 + in_time.minute

	if in_minutes > cutoff_minutes:
		return "Half Day"
	return "Present"


def compute_status(in_time, working_hours, shift):
	if shift:
		# Frappe stores Time fields as datetime.timedelta (seconds since midnight),
		# not datetime.time — so we read total_seconds(), not .hour/.minute
		start_seconds = shift.start_time.total_seconds()
		cutoff_minutes = int(start_seconds // 60)
		cutoff_minutes += shift.grace_period_minutes or 0
		required_hours = shift.required_working_hours or 8
	else:
		cutoff_minutes = 11 * 60
		required_hours = 8

	in_minutes = in_time.hour * 60 + in_time.minute

	if in_minutes > cutoff_minutes:
		return "Half Day"
	if working_hours < required_hours:
		return "Half Day"
	return "Present"


def mark_absentees_and_leaves(date=None):
	target_date = getdate(date or nowdate())

	if is_holiday(target_date):
		return

	active_employees = frappe.get_all("Employee", filters={"status": "Active"}, fields=["name"])

	for emp in active_employees:
		already_marked = frappe.db.exists(
			"Attendance", {"employee": emp.name, "attendance_date": target_date}
		)
		if already_marked:
			continue

		leave = get_approved_leave(emp.name, target_date)
		if leave:
			mark_on_leave(emp.name, target_date, leave.leave_type)
		else:
			frappe.get_doc(
				{
					"doctype": "Attendance",
					"employee": emp.name,
					"attendance_date": target_date,
					"status": "Absent",
				}
			).insert(ignore_permissions=True)

	frappe.db.commit()


def is_holiday(date):
	return bool(frappe.db.exists("Holiday Calendar Item", {"holiday_date": date}))


def get_approved_leave(employee, date):
	return frappe.db.get_value(
		"Leave Application",
		{"employee": employee, "leave_date": date},
		["name", "leave_type"],
		as_dict=True,
	)


def mark_on_leave(employee, date, leave_type=None):
	frappe.get_doc(
		{
			"doctype": "Attendance",
			"employee": employee,
			"attendance_date": date,
			"status": "On Leave",
		}
	).insert(ignore_permissions=True)
 