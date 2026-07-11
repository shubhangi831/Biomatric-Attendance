# Copyright (c) 2026, You and contributors
# For license information, please see license.txt

# import frappe
# from frappe.model.document import Document


# class HolidayCalendar(Document):
# 	pass

import frappe
from frappe.model.document import Document


class HolidayCalendar(Document):
	def validate(self):
		# Prevent duplicate dates within the same calendar
		seen = set()
		for row in self.holidays:
			if row.holiday_date in seen:
				frappe.throw(f"Duplicate holiday date: {row.holiday_date}")
			seen.add(row.holiday_date)


