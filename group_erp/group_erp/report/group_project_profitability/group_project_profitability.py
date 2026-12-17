"""Group Project Profitability: revenue, costs (including recharged staff time) and margin per project.

Revenue = income accounts + the Partner billings clearing account (partner jobs)
Costs   = expense accounts (purchases, recharged staff time, expenses) + the Partner costs clearing account
"""

import frappe
from frappe import _
from frappe.utils import flt


def execute(filters=None):
    filters = frappe._dict(filters or {})
    if not (filters.from_date and filters.to_date):
        frappe.throw(_("Please set From and To."))

    columns = [
        {"fieldname": "project", "label": _("Project"), "fieldtype": "Link", "options": "Project", "width": 140},
        {"fieldname": "project_name", "label": _("Name"), "fieldtype": "Data", "width": 220},
        {"fieldname": "company", "label": _("Company"), "fieldtype": "Link", "options": "Company", "width": 180},
        {"fieldname": "executing_entity", "label": _("Partner"), "fieldtype": "Link", "options": "Executing Entity", "width": 140},
        {"fieldname": "business_line", "label": _("Business line"), "fieldtype": "Link", "options": "Business Line", "width": 160},
        {"fieldname": "revenue", "label": _("Revenue"), "fieldtype": "Currency", "width": 140},
        {"fieldname": "staff_cost", "label": _("Recharged staff cost"), "fieldtype": "Currency", "width": 160},
        {"fieldname": "other_cost", "label": _("Other costs"), "fieldtype": "Currency", "width": 140},
        {"fieldname": "profit", "label": _("Profit"), "fieldtype": "Currency", "width": 140},
        {"fieldname": "margin", "label": _("Margin %"), "fieldtype": "Percent", "width": 100},
    ]

    conditions = ""
    if filters.company:
        conditions += " and p.company = %(company)s"
    if filters.executing_entity:
        conditions += " and p.executing_entity = %(executing_entity)s"
    if filters.business_line:
        conditions += " and p.business_line = %(business_line)s"

    recharge_items = tuple(frappe.get_all("Staff Recharge Run", pluck="recharge_item", distinct=True)) or ("",)
    filters.recharge_items = recharge_items

    rows = frappe.db.sql(
        f"""select p.name as project, p.project_name, p.company, p.executing_entity, p.business_line,
            sum(case when a.root_type = 'Income' or gle.account = co.partner_clearing_account
                then gle.credit - gle.debit else 0 end) as revenue,
            sum(case when (a.root_type = 'Expense' or gle.account = co.partner_cost_account)
                then gle.debit - gle.credit else 0 end) as total_cost
        from `tabProject` p
        join `tabCompany` co on co.name = p.company
        left join `tabGL Entry` gle on gle.project = p.name and gle.is_cancelled = 0
            and gle.posting_date between %(from_date)s and %(to_date)s
            and gle.voucher_type != 'Period Closing Voucher'
        left join `tabAccount` a on a.name = gle.account
        where 1 = 1 {conditions}
        group by p.name, p.project_name, p.company, p.executing_entity, p.business_line
        having revenue != 0 or total_cost != 0
        order by p.company, p.name""",
        filters,
        as_dict=True,
    )

    # Recharged staff cost: purchase invoice lines for the recharge item, booked to the project
    staff = dict(frappe.db.sql(
        """select pii.project, sum(pii.base_net_amount)
        from `tabPurchase Invoice Item` pii
        join `tabPurchase Invoice` pi on pi.name = pii.parent
        where pi.docstatus = 1 and pii.item_code in %(recharge_items)s
            and pi.posting_date between %(from_date)s and %(to_date)s and pii.project is not null
        group by pii.project""",
        filters,
    ))

    for r in rows:
        r.staff_cost = flt(staff.get(r.project))
        r.other_cost = flt(r.total_cost) - r.staff_cost
        r.profit = flt(r.revenue) - flt(r.total_cost)
        r.margin = r.profit / flt(r.revenue) * 100 if flt(r.revenue) else 0
    return columns, rows
