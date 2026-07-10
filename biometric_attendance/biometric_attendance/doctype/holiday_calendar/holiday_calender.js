// Copyright (c) 2026, You and contributors
// For license information, please see license.txt

// frappe.ui.form.on("Holiday Calendar", {
// 	refresh(frm) {

// 	},
// });

frappe.ui.form.on('Holiday Calendar', {
    refresh: function (frm) {
        frm.add_custom_button('Load Holiday Templates', function () {
            if (!frm.doc.calendar_year) {
                frappe.msgprint('Pehle Year field bharo');
                return;
            }
            frappe.call({
                method: 'biometric_attendance.biometric_attendance.utils.get_holiday_templates_for_year',
                args: { year: frm.doc.calendar_year },
                callback: function (r) {
                    if (r.message) {
                        frm.clear_table('holidays');
                        r.message.forEach(function (row) {
                            let child = frm.add_child('holidays');
                            child.holiday_date = row.holiday_date;
                            child.description = row.description;
                        });
                        frm.refresh_field('holidays');
                        frappe.msgprint(
                            'Loaded ' + r.message.length + ' holidays. ' +
                            'Jo dates khaali hain (Holi, Diwali, Eid), unhe bharo, phir Save karo.'
                        );
                    }
                }
            });
        });
    }
});