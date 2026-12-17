frappe.ui.form.on("Staff Allocation", {
	allocations_remove(frm) {
		update_total(frm);
	},
});

frappe.ui.form.on("Staff Allocation Item", {
	percentage(frm) {
		update_total(frm);
	},
});

function update_total(frm) {
	const total = (frm.doc.allocations || []).reduce((sum, r) => sum + flt(r.percentage), 0);
	frm.set_value("total_percentage", total);
}
