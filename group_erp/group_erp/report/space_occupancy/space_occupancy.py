"""Space Occupancy: shared office spaces and real estate units, occupied vs vacant."""

import frappe
from frappe import _
from frappe.utils import flt


def execute(filters=None):
    filters = frappe._dict(filters or {})

    columns = [
        {"fieldname": "company", "label": _("Company"), "fieldtype": "Link", "options": "Company", "width": 200},
        {"fieldname": "category", "label": _("Category"), "fieldtype": "Data", "width": 140},
        {"fieldname": "kind", "label": _("Type"), "fieldtype": "Data", "width": 150},
        {"fieldname": "location", "label": _("Location / property"), "fieldtype": "Data", "width": 200},
        {"fieldname": "total", "label": _("Total"), "fieldtype": "Int", "width": 80},
        {"fieldname": "occupied", "label": _("Occupied / let"), "fieldtype": "Int", "width": 120},
        {"fieldname": "reserved", "label": _("Reserved"), "fieldtype": "Int", "width": 90},
        {"fieldname": "vacant", "label": _("Vacant"), "fieldtype": "Int", "width": 80},
        {"fieldname": "occupancy", "label": _("Occupancy %"), "fieldtype": "Percent", "width": 110},
        {"fieldname": "rent_occupied", "label": _("Rate of occupied (listed)"), "fieldtype": "Currency", "width": 180},
    ]

    company_cond = " and company = %(company)s" if filters.company else ""

    spaces = frappe.db.sql(
        f"""select company, 'Shared office' as category, space_type as kind, ifnull(location, '') as location,
            count(*) as total,
            sum(status = 'Occupied') as occupied,
            sum(status = 'Reserved') as reserved,
            sum(status = 'Available') as vacant,
            sum(case when status = 'Occupied' then ifnull(monthly_rate, 0) else 0 end) as rent_occupied
        from `tabOffice Space` where status != 'Out of Service' {company_cond}
        group by company, space_type, location""",
        filters, as_dict=True,
    )
    units = frappe.db.sql(
        f"""select company, 'Real estate' as category, unit_type as kind, property as location,
            count(*) as total,
            sum(status = 'Let') as occupied,
            sum(status = 'Reserved') as reserved,
            sum(status = 'Vacant') as vacant,
            sum(case when status = 'Let' then ifnull(asking_rent, 0) else 0 end) as rent_occupied
        from `tabProperty Unit` where status != 'Under Maintenance' {company_cond}
        group by company, unit_type, property""",
        filters, as_dict=True,
    )

    rows = spaces + units
    for r in rows:
        r.occupancy = flt(r.occupied) / flt(r.total) * 100 if r.total else 0
    rows.sort(key=lambda r: (r.company or "", r.category, r.location, r.kind or ""))

    total = sum(flt(r.total) for r in rows)
    occupied = sum(flt(r.occupied) for r in rows)
    summary = [
        {"label": _("Spaces and units"), "value": int(total), "datatype": "Int"},
        {"label": _("Occupied / let"), "value": int(occupied), "datatype": "Int"},
        {"label": _("Overall occupancy"), "value": flt(occupied / total * 100, 1) if total else 0, "datatype": "Percent",
         "indicator": "Green" if total and occupied / total >= 0.8 else "Orange"},
    ]
    return columns, rows, None, None, summary
