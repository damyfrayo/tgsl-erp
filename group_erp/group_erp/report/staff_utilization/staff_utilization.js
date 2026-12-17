frappe.query_reports["Staff Utilization"] = {
	filters: [
		{ fieldname: "company", label: __("Employed by"), fieldtype: "Link", options: "Company" },
		{ fieldname: "from_date", label: __("From"), fieldtype: "Date", default: frappe.datetime.month_start(), reqd: 1 },
		{ fieldname: "to_date", label: __("To"), fieldtype: "Date", default: frappe.datetime.month_end(), reqd: 1 },
		{ fieldname: "standard_hours_per_month", label: __("Standard hours per month"), fieldtype: "Float", default: 160 },
	],
};
