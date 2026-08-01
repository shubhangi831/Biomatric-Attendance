# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What this is

`biometric_attendance` is a custom [Frappe framework](https://frappeframework.com/) app (Python 3.10+, requires `frappe` and `pyzk`). It is not a standalone project — it lives as an app inside a Frappe bench at `/home/avesh/myapp` (bench root, sibling apps: `frappe`, `erpnext`, `hrms`, etc.), and it must be run through `bench`, not directly with `python`.

The app syncs punch data from ZKTeco-style biometric devices (via the `pyzk` library or the ADMS push protocol) into Frappe `Attendance` records, with its own lightweight `Employee`, `Shift Type`, `Holiday Calendar`, and `Leave Application` doctypes (this app does not depend on HRMS's doctypes of the same name — it defines its own).

## Commands

All commands are run from the bench root (`/home/avesh/myapp`) using `bench`, against one of the sites in `sites/` (e.g. `newsite.localhost`, the default site).

```bash
# start the dev server (all apps, all sites)
bench start

# apply doctype/schema changes after editing a .json or hooks.py
bench --site newsite.localhost migrate

# run this app's tests (all are currently empty FrappeTestCase stubs)
bench --site newsite.localhost run-tests --app biometric_attendance

# run a single test module / class / method
bench --site newsite.localhost run-tests --module biometric_attendance.biometric_attendance.doctype.attendance.test_attendance
bench --site newsite.localhost run-tests --app biometric_attendance --test test_attendance.TestAttendance

# open a bench/frappe console (python REPL with `frappe` bootstrapped) to call whitelisted
# methods or inspect data directly, e.g. sync_all_devices(), process_logs()
bench --site newsite.localhost console

# rebuild JS/CSS assets after changing anything under public/
bench build --app biometric_attendance
```

There is no separate lint/format config in this app — follow the existing style (tabs in controller `.py`/`.js` files, matching Frappe's own convention).

## Scope

Only make changes inside this app (`apps/biometric_attendance`). Do not edit files in sibling apps (`frappe`, `erpnext`, `hrms`, `fabtrk`, `testapp`) or in `sites/` (site configs, other sites' data) even though they live in the same bench. `bench migrate`/`bench console` commands must still be run against a specific `--site`, but that's just the execution target — it doesn't imply touching that site's other apps or config.

## Architecture

### Two ingestion paths, one processing pipeline

Punches reach the system one of two ways, both writing to the **Biometric Log** doctype:

1. **LAN Pull** — for `Biometric Device` records with `connection_type = "LAN Pull"`. `biometric_puller.py` connects directly to the device over TCP/UDP using `pyzk` (`_connect()` tries several `force_udp`/`ommit_ping` combinations since ZKTeco devices are inconsistent). `sync_all_devices()` is scheduler-driven (every 5 min, see `hooks.py`) and calls `sync_selected_devices()`, which fetches, filters records newer than `last_sync_time` (`filter_new_records`), and writes new `Biometric Log` rows in 5 batches, committing every 50 rows.
2. **Push (ADMS)** — for devices that push data to the server themselves. The device POSTs to `/iclock/cdata` (and legacy `.aspx` variants — see `website_route_rules` in `hooks.py`), routed through `www/iclock_cdata.py` → `adms_handler.handle_cdata()`, which parses tab-delimited punch lines and writes `Biometric Log` rows directly. `/iclock/getrequest` is a required stub endpoint the device polls but is not otherwise used. There's also a REST alternative, `biometric_push_api.receive_punch` (a whitelisted, guest-allowed endpoint), for pushing punches from something other than the ADMS protocol.

Either path leaves `Biometric Log.processed = 0`. `attendance_builder.process_logs()` (scheduler-driven, every 10 min) is the single place that turns unprocessed logs into `Attendance` records: it groups punches by `(employee, date)`, takes the earliest as `in_time` and latest as `out_time`, computes `working_hours`, and derives `status` (Present/Half Day) by comparing punch time against the employee's `Shift Type` (`start_time` + `grace_period_minutes`) and `required_working_hours` — falling back to an 11:00 cutoff / 8-hour requirement if the employee has no shift. A day with only one punch is treated leniently (`compute_status_single_punch`) rather than penalized for a missing `out_time`.

A separate end-of-day job, `mark_absentees_and_leaves` (23:55 daily), fills in `Attendance` for any active employee who has no record for the day: checks `Holiday Calendar Item` first, then `Leave Application`, then marks `Absent` as the fallback. `Attendance.validate()` (in the doctype controller) also independently recalculates `working_hours`/`status` on save, but explicitly skips employees already marked `Holiday`/`On Leave`.

### Employee/device linking

Employees are matched to device punches purely by `Employee.biometric_user_id` (a free-text ID, not a Link) matching the device's numeric user ID — there is no foreign key. `biometric_puller.get_device_employees()` reads the live user list off a device and diffs it against existing `Employee` records; `bulk_create_employees()` (used by the "Show Device Users" dialog in `biometric_device.js`) bulk-creates `Employee` docs for unmapped device users. `map_employees()` is a cleanup utility for `Biometric Log` rows that arrived (typically via Push) before the matching `Employee` existed.

### Scheduler jobs (`hooks.py`)

- `*/5 * * * *` → `biometric_puller.sync_all_devices` (LAN Pull only)
- `*/10 * * * *` → `attendance_builder.process_logs` (all devices, both ingestion paths)
- `55 23 * * *` → `attendance_builder.mark_absentees_and_leaves`
- `0 1 * * *` → `utils.auto_generate_holidays`
- `after_install` → `utils.create_default_holiday_templates`
- `after_migrate` → `utils.setup_default_holidays` (idempotent — safe to run on every migrate; both underlying functions skip existing rows)

### Holidays

`Holiday Template` (recurring fixed-date holidays like Republic Day, plus a few floating ones with no date) is the source of pattern data; `Holiday Calendar` (one per year, via `calendar_year`) holds the actual dated `Holiday Calendar Item` child rows for that year. `utils.py` generates both fixed-date holidays and weekly-offs (default Sunday) into the current and next year's calendar automatically, and de-duplicates by checking existing dates before appending.

### Gotchas specific to this codebase

- Several controller files (`biometric_device.py`, `biometric_log.py`, `holiday_calendar.py`, `attendance.py`) contain a leading block of `#`-commented "empty" class boilerplate followed by the real, uncommented class — this is leftover Frappe scaffolding, not active code; don't be misled by the commented `pass`-only class above the real one.
- `biometric_device.py`'s whitelisted `fetch_now()` method calls `biometric_puller.sync_device`, which does not exist (the real functions are `sync_selected_devices`/`sync_all_devices`) — this method is dead/broken and not what the "Fetch Now" button in `biometric_device.js` actually calls (that button calls `sync_selected_devices` directly).
- Frappe `Time` fields (e.g. `Shift Type.start_time`) come back as `datetime.timedelta`, not `datetime.time` — always read them via `.total_seconds()`, as done throughout `attendance_builder.py` and `attendance.py`.
- `adms_handler.handle_cdata()` currently has debug `print()` statements logging every request; be aware of this if touching device-facing endpoints in a way that matters for log volume.
