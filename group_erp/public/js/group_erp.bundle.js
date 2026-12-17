// Group ERP desk script: fill Executing Entity from the Project on transaction forms.
(() => {
	const PARTNER_DOCTYPES = [
		"Quotation",
		"Sales Order",
		"Delivery Note",
		"Sales Invoice",
		"Purchase Order",
		"Purchase Invoice",
		"Journal Entry",
		"Payment Entry",
	];

	const handlers = {
		project(frm) {
			if (!frm.fields_dict.executing_entity || !frm.doc.project) return;
			frappe.db.get_value("Project", frm.doc.project, "executing_entity").then((r) => {
				const entity = r && r.message && r.message.executing_entity;
				frm.set_value("executing_entity", entity || "");
				frm.set_df_property("executing_entity", "read_only", entity ? 1 : 0);
			});
		},
		refresh(frm) {
			if (!frm.fields_dict.executing_entity) return;
			if (frm.doc.executing_entity) {
				frm.dashboard.set_headline_alert(
					__("Issued in the name of partner {0}", [frappe.utils.escape_html(frm.doc.executing_entity)]),
					"orange"
				);
			}
		},
	};

	PARTNER_DOCTYPES.forEach((dt) => frappe.ui.form.on(dt, handlers));
})();
