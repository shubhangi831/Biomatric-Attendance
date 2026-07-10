// Copyright (c) 2026, You and contributors
// For license information, please see license.txt

// frappe.ui.form.on("Biometric Device", {
// 	refresh(frm) {

// 	},
// });

frappe.ui.form.on('Biometric Device', {
	refresh: function(frm) {
		if (frm.doc.connection_type === 'LAN Pull' && !frm.is_new()) {
			frm.add_custom_button('Fetch Now', function() {
				frappe.show_alert({message: 'Connecting to device...', indicator: 'blue'});

				frm.call('fetch_now').then(r => {
					if (r.message) {
						frappe.msgprint(r.message);
						frm.reload_doc();
					}
				}).catch(err => {
					frappe.msgprint({
						title: 'Fetch Failed',
						message: 'Could not connect to the device. Check the Error Log for details.',
						indicator: 'red'
					});
				});
			});
		}
	}
});