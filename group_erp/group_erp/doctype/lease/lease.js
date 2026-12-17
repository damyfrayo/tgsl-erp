frappe.ui.form.on("Lease", {
	onload(frm) {
		frm.set_query("property_unit", () => ({ filters: { status: ["in", ["Vacant", "Reserved"]] } }));
		frm.set_query("rent_item", () => ({ filters: { is_stock_item: 0, disabled: 0 } }));
		frm.set_query("service_charge_item", () => ({ filters: { is_stock_item: 0, disabled: 0 } }));
	},
	refresh(frm) {
		if (frm.doc.docstatus === 1 && frm.doc.status === "Active") {
			frm.add_custom_button(__("Terminate lease"), () => {
				frappe.prompt(
					{ fieldname: "date", fieldtype: "Date", label: __("Termination date"), reqd: 1, default: frappe.datetime.get_today() },
					(v) =>
						frappe
							.call("group_erp.group_erp.doctype.lease.lease.terminate", { lease: frm.doc.name, termination_date: v.date })
							.then(() => frm.reload_doc()),
					__("Terminate lease"),
					__("Terminate")
				);
			});
			frm.add_custom_button(__("Invoices"), () =>
				frappe.set_route("List", "Sales Invoice", { customer: frm.doc.tenant, remarks: ["like", `%${frm.doc.name}%`] })
			);
		}
	},
});
