import frappe
from frappe.model.document import Document
from frappe.utils import get_datetime


class Attendance(Document):
    def validate(self):
        self.calculate_working_hours()
        self.auto_set_status()

    def calculate_working_hours(self):
        if self.in_time and self.out_time:
            in_dt = get_datetime(self.in_time)
            out_dt = get_datetime(self.out_time)

            if out_dt > in_dt:
                self.working_hours = round((out_dt - in_dt).total_seconds() / 3600, 2)
            else:
                self.working_hours = 0

    def auto_set_status(self):
        # Skip auto-status for Holiday / On Leave — those are set explicitly
        # by attendance_builder.py's end-of-day sweep, not from punch times.
        if self.status in ("Holiday", "On Leave"):
            return

        if not (self.in_time and self.working_hours is not None):
            return

        shift = frappe.get_doc("Shift Type", self.shift_type) if self.shift_type else None
        in_dt = get_datetime(self.in_time)

        if shift:
            # Frappe stores Time fields as timedelta (seconds since midnight)
            start_seconds = shift.start_time.total_seconds()
            cutoff_minutes = int(start_seconds // 60)
            cutoff_minutes += shift.grace_period_minutes or 0
            required_hours = shift.required_working_hours or 8
        else:
            cutoff_minutes = 11 * 60
            required_hours = 8

        in_minutes = in_dt.hour * 60 + in_dt.minute

        if in_minutes > cutoff_minutes:
            self.status = "Half Day"
        elif self.working_hours < required_hours:
            self.status = "Half Day"
        else:
            self.status = "Present"