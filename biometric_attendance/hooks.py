app_name = "biometric_attendance"
app_title = "Biometric Attendance"
app_publisher = "You"
app_description = "Custom biometric attendance sync for Frappe"
app_email = "you@example.com"
app_license = "MIT"

scheduler_events = {
	"cron": {
		"*/5 * * * *": [
			"biometric_attendance.biometric_attendance.biometric_puller.sync_all_devices"
		],
		"*/10 * * * *": [
			"biometric_attendance.biometric_attendance.attendance_builder.process_logs"
		],
		"55 23 * * *": [
			"biometric_attendance.biometric_attendance.attendance_builder.mark_absentees_and_leaves"
		],
		"0 1 * * *": [
			"biometric_attendance.biometric_attendance.utils.auto_generate_holidays"
		],
	}
}

after_install = "biometric_attendance.biometric_attendance.utils.create_default_holiday_templates"

after_migrate = "biometric_attendance.biometric_attendance.utils.setup_default_holidays"

website_route_rules = [
	{"from_route": "/iclock/cdata", "to_route": "iclock_cdata"},
	{"from_route": "/iclock/cdata.aspx", "to_route": "iclock_cdata"},
	{"from_route": "/iclock/getrequest", "to_route": "iclock_getrequest"},
	{"from_route": "/iclock/getrequest.aspx", "to_route": "iclock_getrequest"},
]
