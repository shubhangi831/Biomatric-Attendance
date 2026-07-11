from datetime import date, timedelta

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

WEEKDAY_INDEX = {
    "Monday": 0, "Tuesday": 1, "Wednesday": 2, "Thursday": 3,
    "Friday": 4, "Saturday": 5, "Sunday": 6,
}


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


def get_or_create_holiday_calendar(year):
    name = frappe.db.exists("Holiday Calendar", {"calendar_year": str(year)})
    if name:
        return frappe.get_doc("Holiday Calendar", name)
    doc = frappe.get_doc({"doctype": "Holiday Calendar", "calendar_year": str(year)})
    doc.insert(ignore_permissions=True)
    return doc


def generate_holidays_for_year(year):
    templates = frappe.get_all(
        "Holiday Template",
        filters={"is_fixed_date": 1},
        fields=["holiday_name", "month", "day", "remarks"],
    )
    if not templates:
        print("No fixed-date Holiday Templates found.")
        return

    calendar = get_or_create_holiday_calendar(year)
    existing_dates = {str(row.holiday_date) for row in calendar.holidays}

    count = 0
    for t in templates:
        holiday_date = date(int(year), int(t.month), int(t.day))
        if str(holiday_date) in existing_dates:
            continue
        calendar.append(
            "holidays",
            {"holiday_date": holiday_date, "description": t.remarks or t.holiday_name},
        )
        existing_dates.add(str(holiday_date))
        count += 1

    calendar.save(ignore_permissions=True)
    frappe.db.commit()
    print(f"Generated {count} holidays for {year} from Holiday Template")


def generate_weekly_offs_for_year(year, weekday="Sunday"):
    if weekday not in WEEKDAY_INDEX:
        print(f"Invalid weekday: {weekday}. Must be one of {list(WEEKDAY_INDEX)}")
        return

    calendar = get_or_create_holiday_calendar(year)
    existing_dates = {str(row.holiday_date) for row in calendar.holidays}

    target_idx = WEEKDAY_INDEX[weekday]
    current = date(int(year), 1, 1)
    end = date(int(year), 12, 31)

    count = 0
    while current <= end:
        if current.weekday() == target_idx and str(current) not in existing_dates:
            calendar.append(
                "holidays",
                {"holiday_date": current, "description": f"Weekly Off ({weekday})"},
            )
            existing_dates.add(str(current))
            count += 1
        current += timedelta(days=1)

    calendar.save(ignore_permissions=True)
    frappe.db.commit()
    print(f"Generated {count} weekly-off holidays ({weekday}) for {year}")


def auto_generate_holidays(weekly_off="Sunday"):
    from frappe.utils import nowdate
    current_year = int(nowdate()[:4])
    for year in (current_year, current_year + 1):
        generate_holidays_for_year(year)
        if weekly_off:
            generate_weekly_offs_for_year(year, weekly_off)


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
        rows.append({"holiday_date": holiday_date, "description": t.remarks or t.holiday_name})
    return rows


@frappe.whitelist()
def generate_weekly_offs(year, weekday="Sunday"):
    generate_weekly_offs_for_year(int(year), weekday)
    return {"status": "done"}


@frappe.whitelist()
def get_weekly_off_dates(year, weekday="Sunday"):
    year = int(year)
    if weekday not in WEEKDAY_INDEX:
        frappe.throw(f"Invalid weekday: {weekday}")

    target_idx = WEEKDAY_INDEX[weekday]
    current = date(year, 1, 1)
    end = date(year, 12, 31)

    rows = []
    while current <= end:
        if current.weekday() == target_idx:
            rows.append({"holiday_date": current.isoformat(), "description": f"Weekly Off ({weekday})"})
        current += timedelta(days=1)
    return rows

def setup_default_holidays():
    """Runs automatically after every `bench migrate` (see hooks.py ->
    after_migrate). Safe to run repeatedly — both functions skip anything
    that already exists, so it won't create duplicates."""
    create_default_holiday_templates()
    auto_generate_holidays()

@frappe.whitelist()
def remove_weekly_offs(year, weekday="Sunday"):
    """Removes previously-added weekly-off rows (matching description
    'Weekly Off (<weekday>)') from that year's Holiday Calendar. Other rows
    (Diwali, Republic Day, manually-added ones) are left untouched."""
    name = frappe.db.exists("Holiday Calendar", {"calendar_year": str(year)})
    if not name:
        return {"removed": 0}

    calendar = frappe.get_doc("Holiday Calendar", name)
    target_description = f"Weekly Off ({weekday})"

    before = len(calendar.holidays)
    calendar.holidays = [row for row in calendar.holidays if row.description != target_description]
    removed = before - len(calendar.holidays)

    calendar.save(ignore_permissions=True)
    frappe.db.commit()
    return {"removed": removed}
