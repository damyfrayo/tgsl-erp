"""Staff Utilization: hours logged, billable share and time given to other companies."""

import frappe
from frappe import _
from frappe.utils import flt


def execute(filters=None):
    filters = frappe._dict(filters or {})
    if not (filters.from_date and filters.to_date):
        frappe.throw(_("Please set From and To."))

    columns = [
        {"fieldname": "employee", "label": _("Employee"), "fieldtype": "Link", "options": "Employee", "width": 120},
        {"fieldname": "employee_name", "label": _("Name"), "fieldtype": "Data", "width": 180},
        {"fieldname": "employing_company", "label": _("Employed by"), "fieldtype": "Link", "options": "Company", "width": 200},
        {"fieldname": "total_hours", "label": _("Hours logged"), "fieldtype": "Float", "width": 120},
        {"fieldname": "billable_hours", "label": _("Billable hours"), "fieldtype": "Float", "width": 120},
        {"fieldname": "billable_pct", "label": _("Billable %"), "fieldtype": "Percent", "width": 100},
        {"fieldname": "other_company_hours", "label": _("Hours for other companies"), "fieldtype": "Float", "width": 170},
        {"fieldname": "partner_hours", "label": _("Hours on partner jobs"), "fieldtype": "Float", "width": 160},
        {"fieldname": "capacity_pct", "label": _("Of standard hours"), "fieldtype": "Percent", "width": 140},
    ]

    conditions = ""
    if filters.company:
        conditions += " and e.company = %(company)s"

    rows = frappe.db.sql(
        f"""select ts.employee, e.employee_name, e.company as employing_company,
            sum(td.hours) as total_hours,
            sum(case when td.is_billable = 1 then td.hours else 0 end) as billable_hours,
            sum(case when p.company is not null and p.company != e.company then td.hours else 0 end) as other_company_hours,
            sum(case when p.executing_entity is not null and p.executing_entity != '' then td.hours else 0 end) as partner_hours
        from `tabTimesheet Detail` td
        join `tabTimesheet` ts on ts.name = td.parent
        join `tabEmployee` e on e.name = ts.employee
        left join `tabProject` p on p.name = td.project
        where ts.docstatus = 1 and date(td.from_time) between %(from_date)s and %(to_date)s {conditions}
        group by ts.employee, e.employee_name, e.company
        order by e.company, e.employee_name""",
        filters,
        as_dict=True,
    )

    days = frappe.utils.date_diff(filters.to_date, filters.from_date) + 1
    standard = flt(filters.standard_hours_per_month or 160) * days / 30.4
    for r in rows:
        r.billable_pct = flt(r.billable_hours) / flt(r.total_hours) * 100 if r.total_hours else 0
        r.capacity_pct = flt(r.total_hours) / standard * 100 if standard else 0

    chart = {
        "data": {
            "labels": [r.employee_name for r in rows],
            "datasets": [
                {"name": _("Billable hours"), "values": [flt(r.billable_hours) for r in rows]},
                {"name": _("Non-billable hours"), "values": [flt(r.total_hours) - flt(r.billable_hours) for r in rows]},
            ],
        },
        "type": "bar",
        "barOptions": {"stacked": 1},
    }
    return columns, rows, None, chart
