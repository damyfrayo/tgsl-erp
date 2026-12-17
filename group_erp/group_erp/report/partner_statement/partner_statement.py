"""Partner Statement: everything recorded for one Executing Entity, by account.

Reads GL Entry, which carries the Executing Entity accounting dimension.
"""

import frappe
from frappe import _
from frappe.utils import flt


def execute(filters=None):
    filters = frappe._dict(filters or {})
    for key in ("company", "executing_entity", "from_date", "to_date"):
        if not filters.get(key):
            frappe.throw(_("Please set {0}.").format(frappe.unscrub(key)))

    columns = [
        {"fieldname": "account", "label": _("Account"), "fieldtype": "Link", "options": "Account", "width": 300},
        {"fieldname": "opening", "label": _("Opening balance"), "fieldtype": "Currency", "width": 150},
        {"fieldname": "debit", "label": _("Debit"), "fieldtype": "Currency", "width": 140},
        {"fieldname": "credit", "label": _("Credit"), "fieldtype": "Currency", "width": 140},
        {"fieldname": "closing", "label": _("Closing balance (Dr − Cr)"), "fieldtype": "Currency", "width": 170},
    ]

    rows = frappe.db.sql(
        """
        select account,
            sum(case when posting_date < %(from_date)s then debit - credit else 0 end) as opening,
            sum(case when posting_date >= %(from_date)s then debit else 0 end) as debit,
            sum(case when posting_date >= %(from_date)s then credit else 0 end) as credit
        from `tabGL Entry`
        where is_cancelled = 0
            and company = %(company)s
            and executing_entity = %(executing_entity)s
            and posting_date <= %(to_date)s
        group by account
        order by account
        """,
        filters,
        as_dict=True,
    )
    for r in rows:
        r.closing = flt(r.opening) + flt(r.debit) - flt(r.credit)

    return columns, rows
