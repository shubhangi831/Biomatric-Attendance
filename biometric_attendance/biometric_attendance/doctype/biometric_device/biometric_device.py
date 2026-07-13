# Copyright (c) 2026, You and contributors
# For license information, please see license.txt

import frappe
from frappe.model.document import Document


class BiometricDevice(Document):
	pass

# import frappe
# from frappe.model.document import Document
# from frappe.utils import now_datetime


# class BiometricDevice(Document):
	@frappe.whitelist()
	def fetch_now(self):
		"""Called from the "Fetch Now" button — connects to this device
		immediately, pulls punches, and updates connection_status."""
		from biometric_attendance.biometric_attendance.biometric_puller import sync_device

		device_data = frappe._dict(
			{
				"name": self.name,
				"ip_address": self.ip_address,
				"port": self.port,
				"last_sync_time": self.last_sync_time,
			}
		)

		try:
			sync_device(device_data)
			frappe.db.set_value(
				"Biometric Device", self.name, "connection_status", "Connected"
			)
			frappe.db.commit()
			return "Connected successfully. Check Biometric Log for new entries."
		except Exception:
			frappe.db.set_value(
				"Biometric Device", self.name, "connection_status", "Failed"
			)
			frappe.db.commit()
			frappe.log_error(
				title=f"Biometric fetch_now failed: {self.name}",
				message=frappe.get_traceback(),
			)
			frappe.throw("Could not connect to the device. Check the Error Log for details.")


