frappe.ui.form.on("Meeting Room Booking", {
	onload(frm) {
		frm.set_query("meeting_room", () => ({
			filters: { space_type: "Meeting Room", status: ["!=", "Out of Service"] },
		}));
		frm.set_query("membership", () => ({ filters: { docstatus: 1, status: "Active" } }));
	},
	from_time(frm) {
		if (frm.doc.from_time && !frm.doc.to_time) {
			frm.set_value("to_time", frappe.datetime.add_minutes(frm.doc.from_time, 60));
		}
	},
});
