import frappe
from frappe.model.document import Document


class BiometricLog(Document):
    def before_insert(self):
        if not self.employee and self.biometric_user_id:
            employee = frappe.db.get_value(
                "Employee",
                {"biometric_user_id": self.biometric_user_id, "status": "Active"},
                "name",
            )
        if employee:
            self.employee = employee
