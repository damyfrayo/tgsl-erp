frappe.query_reports["Group Project Profitability"] = {
	filters: [
		{ fieldname: "company", label: __("Company"), fieldtype: "Link", options: "Company" },
		{ fieldname: "executing_entity", label: __("Partner"), fieldtype: "Link", options: "Executing Entity" },
		{ fieldname: "business_line", label: __("Business line"), fieldtype: "Link", options: "Business Line" },
		{ fieldname: "from_date", label: __("From"), fieldtype: "Date", default: frappe.datetime.year_start(), reqd: 1 },
		{ fieldname: "to_date", label: __("To"), fieldtype: "Date", default: frappe.datetime.get_today(), reqd: 1 },
	],
};
