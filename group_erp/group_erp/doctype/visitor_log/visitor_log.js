frappe.ui.form.on("Visitor Log", {
	refresh(frm) {
		if (!frm.is_new() && !frm.doc.check_out) {
			frm.add_custom_button(__("Check out now"), () => {
				frm.set_value("check_out", frappe.datetime.now_datetime());
				frm.save();
			}).addClass("btn-primary");
		}
	},
});
