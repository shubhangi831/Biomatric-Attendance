from datetime import date

import frappe


DEFAULT_HOLIDAY_TEMPLATES = [
    {"holiday_name": "Republic Day", "is_fixed_date": 1, "month": "1", "day": 26},
    {"holiday_name": "Labour Day", "is_fixed_date": 1, "month": "5", "day": 1},
    {"holiday_name": "Independence Day", "is_fixed_date": 1, "month": "8", "day": 15},
    {"holiday_name": "Gandhi Jayanti", "is_fixed_date": 1, "month": "10", "day": 2},
    {"holiday_name": "Christmas", "is_fixed_date": 1, "month": "12", "day": 25},
    {"holiday_name": "Holi", "is_fixed_date": 0},
    {"holiday_name": "Diwali", "is_fixed_date": 0},
    {"holiday_name": "Eid", "is_fixed_date": 0},
]


def create_default_holiday_templates():
    count = 0
    for template in DEFAULT_HOLIDAY_TEMPLATES:
        if frappe.db.exists("Holiday Template", template["holiday_name"]):
            continue

        doc = {
            "doctype": "Holiday Template",
            "holiday_name": template["holiday_name"],
            "is_fixed_date": template.get("is_fixed_date", 0),
            "remarks": template["holiday_name"],
        }
        if template.get("is_fixed_date"):
            doc["month"] = template["month"]
            doc["day"] = template["day"]

        frappe.get_doc(doc).insert(ignore_permissions=True)
        count += 1

    frappe.db.commit()
    print(f"Created {count} default Holiday Templates")


def generate_holidays_for_year(year):
    templates = frappe.get_all(
        "Holiday Template",
        filters={"is_fixed_date": 1},
        fields=["holiday_name", "month", "day", "remarks"],
    )

    if not templates:
        print("No fixed-date Holiday Templates found.")
        return

    count = 0
    for t in templates:
        holiday_date = date(int(year), int(t.month), int(t.day))

        if frappe.db.exists("Holiday List", {"holiday_date": holiday_date}):
            continue

        frappe.get_doc(
            {
                "doctype": "Holiday List",
                "holiday_date": holiday_date,
                "description": t.remarks or t.holiday_name,
            }
        ).insert(ignore_permissions=True)
        count += 1

    frappe.db.commit()
    print(f"Generated {count} holidays for {year} from Holiday Template")


def auto_generate_holidays():
    from frappe.utils import nowdate

    current_year = int(nowdate()[:4])
    generate_holidays_for_year(current_year)
    generate_holidays_for_year(current_year + 1)


@frappe.whitelist()
def get_holiday_templates_for_year(year):
    year = int(year)
    templates = frappe.get_all(
        "Holiday Template",
        fields=["holiday_name", "month", "day", "is_fixed_date", "remarks"],
    )

    rows = []
    for t in templates:
        if t.is_fixed_date and t.month and t.day:
            holiday_date = date(year, int(t.month), int(t.day)).isoformat()
        else:
            holiday_date = None

        rows.append(
            {
                "holiday_date": holiday_date,
                "description": t.remarks or t.holiday_name,
            }
        )

    return rows