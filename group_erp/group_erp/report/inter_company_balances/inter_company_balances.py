"""Inter-company Balances: what each group company owes, and is owed by, each other one.

Uses ledger balances against internal customers and internal suppliers
(Customer / Supplier with 'Represents Company' set).
"""

import frappe
from frappe import _
from frappe.utils import flt, today


def execute(filters=None):
    filters = frappe._dict(filters or {})
    filters.as_on = filters.as_on or today()

    columns = [
        {"fieldname": "company", "label": _("Company"), "fieldtype": "Link", "options": "Company", "width": 240},
        {"fieldname": "counterparty", "label": _("Other group company"), "fieldtype": "Link", "options": "Company", "width": 240},
        {"fieldname": "receivable", "label": _("Owed to us"), "fieldtype": "Currency", "width": 150},
        {"fieldname": "payable", "label": _("We owe"), "fieldtype": "Currency", "width": 150},
        {"fieldname": "net", "label": _("Net (owed to us − we owe)"), "fieldtype": "Currency", "width": 190},
        {"fieldname": "mirror_net", "label": _("Their books show (net)"), "fieldtype": "Currency", "width": 180},
        {"fieldname": "difference", "label": _("Difference to reconcile"), "fieldtype": "Currency", "width": 180},
    ]

    receivable = frappe.db.sql(
        """select gle.company, c.represents_company as counterparty, sum(gle.debit - gle.credit) as amount
        from `tabGL Entry` gle
        join `tabCustomer` c on c.name = gle.party
        where gle.is_cancelled = 0 and gle.party_type = 'Customer' and c.is_internal_customer = 1
            and gle.posting_date <= %(as_on)s
        group by gle.company, c.represents_company""",
        filters, as_dict=True,
    )
    payable = frappe.db.sql(
        """select gle.company, s.represents_company as counterparty, sum(gle.credit - gle.debit) as amount
        from `tabGL Entry` gle
        join `tabSupplier` s on s.name = gle.party
        where gle.is_cancelled = 0 and gle.party_type = 'Supplier' and s.is_internal_supplier = 1
            and gle.posting_date <= %(as_on)s
        group by gle.company, s.represents_company""",
        filters, as_dict=True,
    )

    pairs = {}
    for r in receivable:
        pairs.setdefault((r.company, r.counterparty), frappe._dict(receivable=0, payable=0)).receivable += flt(r.amount)
    for r in payable:
        pairs.setdefault((r.company, r.counterparty), frappe._dict(receivable=0, payable=0)).payable += flt(r.amount)

    data = []
    for (company, counterparty), v in sorted(pairs.items(), key=lambda kv: (kv[0][0] or "", kv[0][1] or "")):
        if filters.company and company != filters.company:
            continue
        net = flt(v.receivable - v.payable, 2)
        mirror = pairs.get((counterparty, company))
        mirror_net = flt(mirror.receivable - mirror.payable, 2) if mirror else 0
        data.append({
            "company": company, "counterparty": counterparty,
            "receivable": v.receivable, "payable": v.payable, "net": net,
            "mirror_net": mirror_net,
            # Our net should be the exact opposite of theirs
            "difference": flt(net + mirror_net, 2),
        })
    return columns, data
