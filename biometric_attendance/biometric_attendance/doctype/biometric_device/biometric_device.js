// Copyright (c) 2026, You and contributors
// For license information, please see license.txt

// frappe.ui.form.on("Biometric Device", {
// 	refresh(frm) {
// 		if (frm.is_new()) return;

// 		frm.add_custom_button(__("Test Connection"), function () {
// 			if (!frm.doc.ip_address) {
// 				frappe.msgprint({ message: __("Please enter an IP Address before testing."), indicator: "orange" });
// 				return;
// 			}
// 			frappe.call({
// 				method: "biometric_attendance.biometric_attendance.biometric_puller.test_connection",
// 				args: { device_name: frm.doc.name },
// 				freeze: true,
// 				freeze_message: __("Connecting to device..."),
// 				callback(r) {
// 					if (!r.message) return;
// 					const formatted = (r.message.message || "").replace(/\n/g, "<br>");
// 					if (r.message.success) {
// 						frappe.msgprint({
// 							title: __("Connection Successful"),
// 							message: `<pre style="white-space:pre-wrap;font-family:inherit;">${formatted}</pre>`,
// 							indicator: "green",
// 						});
// 					} else {
// 						frappe.msgprint({
// 							title: __("Connection Failed"),
// 							message: `<pre style="white-space:pre-wrap;font-family:inherit;">${formatted}</pre>`,
// 							indicator: "red",
// 						});
// 					}
// 					frm.reload_doc();
// 				},
// 			});
// 		}).addClass("btn-primary");

// 		frm.add_custom_button(__("Fetch Now"), function () {
// 			frappe.call({
// 				method: "biometric_attendance.biometric_attendance.biometric_puller.sync_selected_devices",
// 				args: { device_names: [frm.doc.name], auto_process: 1 },
// 				freeze: true,
// 				freeze_message: __("Fetching and processing..."),
// 				callback(r) {
// 					if (r.message && r.message[0]) {
// 						const res = r.message[0];
// 						if (res.status === "ok") {
// 							frappe.msgprint(
// 								`${res.total} record(s) found and processed into Attendance.`
// 							);
// 						} else {
// 							frappe.msgprint(`Failed: ${res.error}`);
// 						}
// 					}
// 					frm.reload_doc();
// 				},
// 			});
// 		});
		
// 		frm.add_custom_button(__("Show Device Users"), function () {
// 			frappe.call({
// 				method: "biometric_attendance.biometric_attendance.biometric_puller.get_device_employees",
// 				args: { device_name: frm.doc.name },
// 				freeze: true,
// 				freeze_message: __("Reading device user list..."),
// 				callback(r) {
// 					if (!r.message) return;
// 					if (!r.message.success) {
// 						frappe.msgprint(__("Error: ") + r.message.message);
// 						return;
// 					}
// 					show_device_users_dialog(r.message.users, r.message.total);
// 				},
// 			});
// 		});

// 		function show_device_users_dialog(users, total) {
// 			let selected = {};
// 			users.forEach((u) => {
// 				if (!u.is_mapped) selected[u.device_id] = true;
// 			});

// 			let d = new frappe.ui.Dialog({
// 				title: __("Device Users ({0} total)", [total]),
// 				size: "large",
// 				fields: [
// 					{
// 						fieldname: "shift_type",
// 						fieldtype: "Link",
// 						options: "Shift Type",
// 						label: __("Shift Type for new Employees"),
// 						reqd: 1,
// 					},
// 					{ fieldname: "users_html", fieldtype: "HTML" },
// 				],
// 				primary_action_label: __("Create Employees for Selected"),
// 				primary_action() {
// 					let shift_type = d.get_value("shift_type");
// 					if (!shift_type) {
// 						frappe.show_alert({ message: __("Please select a Shift Type first."), indicator: "orange" }, 4);
// 						return;
// 					}
// 					let selected_users = users.filter((u) => selected[u.device_id]);
// 					if (!selected_users.length) {
// 						frappe.show_alert({ message: __("No unmapped users selected."), indicator: "orange" }, 4);
// 						return;
// 					}
// 					frappe.call({
// 						method: "biometric_attendance.biometric_attendance.biometric_puller.bulk_create_employees",
// 						args: {
// 							users_json: selected_users.map((u) => ({ device_id: u.device_id, device_name: u.device_name })),
// 							shift_type: shift_type,
// 						},
// 						freeze: true,
// 						freeze_message: __("Creating Employees..."),
// 						callback(res) {
// 							if (!res.message) return;
// 							let msg = __("{0} Employee(s) created. {1} already existed, skipped.", [
// 								res.message.created,
// 								res.message.skipped,
// 							]);
// 							if (res.message.failed && res.message.failed.length) {
// 								msg += "<br><br>" + __("{0} failed:", [res.message.failed.length]) + "<br>";
// 								msg += res.message.failed.map((f) => `${f.device_id} (${f.name}): ${f.error}`).join("<br>");
// 							}
// 							frappe.msgprint(msg);
// 							d.hide();
// 						},
// 					});
// 				},
// 			});
// 			d.show();

// 			function render_rows() {
// 				let container = d.fields_dict.users_html.$wrapper;
// 				let rows = users
// 					.map(
// 						(u) => `
// 					<tr>
// 						<td>
// 							<input type="checkbox" class="user-checkbox" data-id="${u.device_id}"
// 								${u.is_mapped ? "disabled" : ""} ${selected[u.device_id] ? "checked" : ""} />
// 						</td>
// 						<td>${u.device_id}</td>
// 						<td>${u.device_name || "-"}</td>
// 						<td>${u.is_mapped ? "✓ " + u.employee_name : '<span style="color:#e74c3c;">✗ Not mapped</span>'}</td>
// 					</tr>`
// 					)
// 					.join("");

// 				container.html(`
// 					<div style="display:flex;justify-content:flex-end;gap:12px;margin-bottom:8px;">
// 						<a href="#" class="sel-all-unmapped" style="font-size:12px;cursor:pointer;">✓ Select All Unmapped</a>
// 						<a href="#" class="desel-all" style="font-size:12px;cursor:pointer;">✗ Deselect All</a>
// 					</div>
// 					<div style="max-height:400px;overflow-y:auto;">
// 						<table class="table table-bordered">
// 							<tr><th></th><th>Device ID</th><th>Name on Device</th><th>Employee Mapping</th></tr>
// 							${rows}
// 						</table>
// 					</div>`);

// 				container.find(".user-checkbox").on("change", function () {
// 					selected[$(this).data("id")] = this.checked;
// 				});
// 				container.find(".sel-all-unmapped").on("click", (e) => {
// 					e.preventDefault();
// 					users.forEach((u) => {
// 						if (!u.is_mapped) selected[u.device_id] = true;
// 					});
// 					render_rows();
// 				});
// 				container.find(".desel-all").on("click", (e) => {
// 					e.preventDefault();
// 					users.forEach((u) => (selected[u.device_id] = false));
// 					render_rows();
// 				});
// 			}
// 			render_rows();
// 		}
// 	},
// });


frappe.ui.form.on("Biometric Device", {
	refresh(frm) {
		if (frm.is_new()) return;

		if (frm.doc.connection_type === "LAN Pull") {
			add_pull_buttons(frm);
		} else if (frm.doc.connection_type === "Push") {
			add_push_buttons(frm);
		}
	},
});

function add_pull_buttons(frm) {
	frm.add_custom_button(__("Test Connection"), function () {
		if (!frm.doc.ip_address) {
			frappe.msgprint({ message: __("Please enter an IP Address before testing."), indicator: "orange" });
			return;
		}
		frappe.call({
			method: "biometric_attendance.biometric_attendance.biometric_puller.test_connection",
			args: { device_name: frm.doc.name },
			freeze: true,
			freeze_message: __("Connecting to device..."),
			callback(r) {
				if (!r.message) return;
				const formatted = (r.message.message || "").replace(/\n/g, "<br>");
				frappe.msgprint({
					title: r.message.success ? __("Connection Successful") : __("Connection Failed"),
					message: `<pre style="white-space:pre-wrap;font-family:inherit;">${formatted}</pre>`,
					indicator: r.message.success ? "green" : "red",
				});
				frm.reload_doc();
			},
		});
	}).addClass("btn-primary");

	frm.add_custom_button(__("Fetch Now"), function () {
		frappe.call({
			method: "biometric_attendance.biometric_attendance.biometric_puller.sync_selected_devices",
			args: { device_names: [frm.doc.name], auto_process: 1 },
			freeze: true,
			freeze_message: __("Fetching and processing..."),
			callback(r) {
				if (r.message && r.message[0]) {
					const res = r.message[0];
					frappe.msgprint(
						res.status === "ok"
							? `${res.total} record(s) found and processed into Attendance.`
							: `Failed: ${res.error}`
					);
				}
				frm.reload_doc();
			},
		});
	});

	frm.add_custom_button(__("Show Device Users"), function () {
		frappe.call({
			method: "biometric_attendance.biometric_attendance.biometric_puller.get_device_employees",
			args: { device_name: frm.doc.name },
			freeze: true,
			freeze_message: __("Reading device user list..."),
			callback(r) {
				if (!r.message) return;
				if (!r.message.success) {
					frappe.msgprint(__("Error: ") + r.message.message);
					return;
				}
				show_device_users_dialog(r.message.users, r.message.total);
			},
		});
	});

	function show_device_users_dialog(users, total) {
		let selected = {};
		users.forEach((u) => { if (!u.is_mapped) selected[u.device_id] = true; });

		let d = new frappe.ui.Dialog({
			title: __("Device Users ({0} total)", [total]),
			size: "large",
			fields: [
				{ fieldname: "shift_type", fieldtype: "Link", options: "Shift Type", label: __("Shift Type for new Employees"), reqd: 1 },
				{ fieldname: "users_html", fieldtype: "HTML" },
			],
			primary_action_label: __("Create Employees for Selected"),
			primary_action() {
				let shift_type = d.get_value("shift_type");
				if (!shift_type) {
					frappe.show_alert({ message: __("Please select a Shift Type first."), indicator: "orange" }, 4);
					return;
				}
				let selected_users = users.filter((u) => selected[u.device_id]);
				if (!selected_users.length) {
					frappe.show_alert({ message: __("No unmapped users selected."), indicator: "orange" }, 4);
					return;
				}
				frappe.call({
					method: "biometric_attendance.biometric_attendance.biometric_puller.bulk_create_employees",
					args: {
						users_json: selected_users.map((u) => ({ device_id: u.device_id, device_name: u.device_name })),
						shift_type: shift_type,
						source_device: frm.doc.name,
					},
					freeze: true,
					freeze_message: __("Creating Employees..."),
					callback(res) {
						if (!res.message) return;
						let msg = __("{0} Employee(s) created. {1} already existed, skipped.", [res.message.created, res.message.skipped]);
						frappe.msgprint(msg);
						d.hide();
					},
				});
			},
		});
		d.show();

		function render_rows() {
			let container = d.fields_dict.users_html.$wrapper;
			let rows = users.map((u) => `
				<tr>
					<td><input type="checkbox" class="user-checkbox" data-id="${u.device_id}"
						${u.is_mapped ? "disabled" : ""} ${selected[u.device_id] ? "checked" : ""} /></td>
					<td>${u.device_id}</td>
					<td>${u.device_name || "-"}</td>
					<td>${u.is_mapped ? "✓ " + u.employee_name : '<span style="color:#e74c3c;">✗ Not mapped</span>'}</td>
				</tr>`).join("");

			container.html(`
				<div style="display:flex;justify-content:flex-end;gap:12px;margin-bottom:8px;">
					<a href="#" class="sel-all-unmapped" style="font-size:12px;cursor:pointer;">✓ Select All Unmapped</a>
					<a href="#" class="desel-all" style="font-size:12px;cursor:pointer;">✗ Deselect All</a>
				</div>
				<div style="max-height:400px;overflow-y:auto;">
					<table class="table table-bordered">
						<tr><th></th><th>Device ID</th><th>Name on Device</th><th>Employee Mapping</th></tr>
						${rows}
					</table>
				</div>`);

			container.find(".user-checkbox").on("change", function () { selected[$(this).data("id")] = this.checked; });
			container.find(".sel-all-unmapped").on("click", (e) => { e.preventDefault(); users.forEach((u) => { if (!u.is_mapped) selected[u.device_id] = true; }); render_rows(); });
			container.find(".desel-all").on("click", (e) => { e.preventDefault(); users.forEach((u) => (selected[u.device_id] = false)); render_rows(); });
		}
		render_rows();
	}
}

function add_push_buttons(frm) {
	frm.dashboard.add_comment(
		__("This device pushes data automatically. Use the button below to convert already-received data into Attendance for this device only."),
		"blue", true
	);

	frm.add_custom_button(__("Process This Device's Logs"), function () {
		frappe.call({
			method: "biometric_attendance.biometric_attendance.biometric_puller.process_device_logs",
			args: { device_name: frm.doc.name },
			freeze: true,
			freeze_message: __("Processing logs for this device..."),
			callback(r) {
				if (r.message) frappe.msgprint(r.message.message);
				frm.reload_doc();
			},
		});
	}).addClass("btn-primary");
}


