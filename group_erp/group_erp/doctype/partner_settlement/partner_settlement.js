frappe.ui.form.on("Partner Settlement", {
	onload(frm) {
		if (frm.is_new() && !frm.doc.from_date) {
			const last_month_end = frappe.datetime.add_days(frappe.datetime.month_start(), -1);
			frm.set_value("from_date", frappe.datetime.month_start(last_month_end));
			frm.set_value("to_date", last_month_end);
		}
		frm.set_query("executing_entity", () => ({
			filters: frm.doc.company ? { managing_company: frm.doc.company } : {},
		}));
	},
	executing_entity(frm) {
		if (!frm.doc.executing_entity) return;
		frappe
			.call("group_erp.group_erp.doctype.partner_settlement.partner_settlement.default_fee", {
				executing_entity: frm.doc.executing_entity,
			})
			.then((r) => frm.set_value("fee_percent", r.message || 0));
	},
	refresh(frm) {
		if (frm.doc.docstatus === 0 && !frm.is_new()) {
			frm.add_custom_button(__("Recalculate"), () => frm.save());
		}
	},
});
