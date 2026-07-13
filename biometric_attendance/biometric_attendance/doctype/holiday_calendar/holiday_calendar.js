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

        frm.add_custom_button('Add Weekly Offs', function () {
            if (!frm.doc.calendar_year) {
                frappe.msgprint('Pehle Year field bharo');
                return;
            }
            frappe.prompt(
                {
                    fieldname: 'weekday',
                    label: 'Weekly Off Day',
                    fieldtype: 'Select',
                    options: 'Sunday\nMonday\nTuesday\nWednesday\nThursday\nFriday\nSaturday',
                    default: 'Sunday',
                    reqd: 1
                },
                function (values) {
                    frappe.call({
                        method: 'biometric_attendance.biometric_attendance.utils.get_weekly_off_dates',
                        args: { year: frm.doc.calendar_year, weekday: values.weekday },
                        callback: function (r) {
                            if (r.message) {
                                const existing_dates = (frm.doc.holidays || []).map((h) => h.holiday_date);
                                let added = 0;
                                r.message.forEach(function (row) {
                                    if (!existing_dates.includes(row.holiday_date)) {
                                        let child = frm.add_child('holidays');
                                        child.holiday_date = row.holiday_date;
                                        child.description = row.description;
                                        added++;
                                    }
                                });
                                frm.refresh_field('holidays');
                                frappe.msgprint(
                                    added + ' ' + values.weekday + ' holiday(s) added. Ab Save karo.'
                                );
                            }
                        }
                    });
                },
                'Select Weekly Off Day',
                'Add'
            );
        });

        frm.add_custom_button('Remove Weekly Offs', function () {
            if (!frm.doc.calendar_year) {
                frappe.msgprint('Pehle Year field bharo');
                return;
            }
            frappe.prompt(
                {
                    fieldname: 'weekday',
                    label: 'Weekly Off Day to Remove',
                    fieldtype: 'Select',
                    options: 'Sunday\nMonday\nTuesday\nWednesday\nThursday\nFriday\nSaturday',
                    default: 'Sunday',
                    reqd: 1
                },
                function (values) {
                    frappe.confirm(
                        'Kya aap sach mein saare ' + values.weekday + ' weekly-offs hatana chahte ho is saal ke liye?',
                        function () {
                            frappe.call({
                                method: 'biometric_attendance.biometric_attendance.utils.remove_weekly_offs',
                                args: { year: frm.doc.calendar_year, weekday: values.weekday },
                                freeze: true,
                                callback: function (r) {
                                    if (r.message) {
                                        frappe.msgprint(r.message.removed + ' entries removed.');
                                        frm.reload_doc();
                                    }
                                }
                            });
                        }
                    );
                },
                'Select Weekly Off Day to Remove',
                'Remove'
            );
        });
    }
});


