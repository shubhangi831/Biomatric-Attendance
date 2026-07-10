// Copyright (c) 2026, You and contributors
// For license information, please see license.txt

// frappe.ui.form.on("Attendance", {
// 	refresh(frm) {

// 	},
// });
frappe.ui.form.on('Attendance', {
	in_time: function(frm) {
		calculate_working_hours(frm);
	},
	out_time: function(frm) {
		calculate_working_hours(frm);
	}
});

function calculate_working_hours(frm) {
	if (frm.doc.in_time && frm.doc.out_time) {
		let in_dt = moment(frm.doc.in_time);
		let out_dt = moment(frm.doc.out_time);

		if (out_dt.isAfter(in_dt)) {
			let hours = out_dt.diff(in_dt, 'minutes') / 60;
			frm.set_value('working_hours', Math.round(hours * 100) / 100);
		} else {
			frm.set_value('working_hours', 0);
		}
	}
}