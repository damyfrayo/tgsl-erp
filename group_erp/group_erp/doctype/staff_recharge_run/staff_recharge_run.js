frappe.ui.form.on("Staff Recharge Run", {
	onload(frm) {
		if (frm.is_new() && !frm.doc.from_date) {
			// Default to last month
			const first_of_this_month = frappe.datetime.month_start();
			const last_month_end = frappe.datetime.add_days(first_of_this_month, -1);
			frm.set_value("from_date", frappe.datetime.month_start(last_month_end));
			frm.set_value("to_date", last_month_end);
		}
		frm.set_query("recharge_item", () => ({ filters: { is_stock_item: 0, disabled: 0 } }));
	},
	refresh(frm) {
		if (frm.doc.docstatus === 0 && !frm.is_new()) {
			frm.add_custom_button(__("Get lines to recharge"), () => {
				frm.call("get_lines").then(() => frm.reload_doc());
			}).addClass("btn-primary");
		}
		if (frm.doc.docstatus === 1 && (frm.doc.invoices || []).length) {
			frm.dashboard.set_headline_alert(
				__("{0} invoice(s) created. Review the draft bills in each receiving company.", [
					frm.doc.invoices.length,
				]),
				"green"
			);
		}
	},
});
