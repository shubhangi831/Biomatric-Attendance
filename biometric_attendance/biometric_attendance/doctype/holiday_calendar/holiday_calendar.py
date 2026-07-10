import frappe
from frappe.model.document import Document


class HolidayCalendar(Document):
    def on_update(self):
        created = 0
        for row in self.holidays:
            if not row.holiday_date:
                continue
            if frappe.db.exists("Holiday List", {"holiday_date": row.holiday_date}):
                continue
            frappe.get_doc(
                {
                    "doctype": "Holiday List",
                    "holiday_date": row.holiday_date,
                    "description": row.description,
                }
            ).insert(ignore_permissions=True)
            created += 1

        if created:
            frappe.msgprint(f"{created} new holiday(s) added to Holiday List")
