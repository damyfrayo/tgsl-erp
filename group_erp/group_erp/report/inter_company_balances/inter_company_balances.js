frappe.query_reports["Inter-company Balances"] = {
	filters: [
		{ fieldname: "company", label: __("Company"), fieldtype: "Link", options: "Company" },
		{ fieldname: "as_on", label: __("As on"), fieldtype: "Date", default: frappe.datetime.get_today(), reqd: 1 },
	],
	formatter(value, row, column, data, default_formatter) {
		value = default_formatter(value, row, column, data);
		if (column.fieldname === "difference" && data && Math.abs(data.difference || 0) > 0.01) {
			value = `<span style="color:#9A4508;font-weight:600">${value} · ${__("check")}</span>`;
		}
		return value;
	},
};
