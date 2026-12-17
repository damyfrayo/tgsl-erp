frappe.ui.form.on("Coworking Membership", {
	onload(frm) {
		frm.set_query("plan", () => ({ filters: { active: 1 } }));
		frm.set_query("office_space", () => ({
			filters: {
				company: frm.doc.company || undefined,
				space_type: ["in", ["Dedicated Desk", "Private Office", "Other"]],
				status: ["in", ["Available", "Reserved"]],
			},
		}));
	},
	start_date(frm) {
		if (frm.doc.start_date && !frm.doc.end_date) {
			frm.set_value("end_date", frappe.datetime.add_days(frappe.datetime.add_months(frm.doc.start_date, 12), -1));
		}
	},
	refresh(frm) {
		if (frm.doc.docstatus !== 1) return;
		if (frm.doc.status === "Active") {
			const left = Math.max((frm.doc.included_meeting_hours || 0) - (frm.doc.meeting_hours_used || 0), 0);
			frm.dashboard.set_headline_alert(
				__("{0} meeting room hours left this period · Wi-Fi: {1}", [left, __(frm.doc.wifi_access)]),
				frm.doc.wifi_access === "To activate" || frm.doc.wifi_access === "To revoke" ? "orange" : "blue"
			);
			frm.add_custom_button(__("Book meeting room"), () =>
				frappe.new_doc("Meeting Room Booking", { membership: frm.doc.name, member: frm.doc.member })
			);
			frm.add_custom_button(__("Add charge"), () =>
				frappe.new_doc("Coworking Charge", { membership: frm.doc.name })
			);
			frm.add_custom_button(
				__("Terminate"),
				() =>
					frappe.prompt(
						{ fieldname: "date", fieldtype: "Date", label: __("Last day"), reqd: 1, default: frappe.datetime.get_today() },
						(v) =>
							frappe
								.call("group_erp.group_erp.doctype.coworking_membership.coworking_membership.terminate", {
									membership: frm.doc.name,
									termination_date: v.date,
								})
								.then(() => frm.reload_doc()),
						__("Terminate membership"),
						__("Terminate")
					),
				__("Actions")
			);
		}
		if (frm.doc.wifi_access === "To activate") {
			frm.add_custom_button(__("Mark Wi-Fi active"), () => frm.set_value("wifi_access", "Active").then(() => frm.save("Update")), __("Wi-Fi"));
		}
		if (frm.doc.wifi_access === "To revoke") {
			frm.add_custom_button(__("Mark Wi-Fi revoked"), () => frm.set_value("wifi_access", "Revoked").then(() => frm.save("Update")), __("Wi-Fi"));
		}
	},
});
