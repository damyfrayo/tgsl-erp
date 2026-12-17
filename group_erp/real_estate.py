"""Real Estate background jobs: draft rent invoices when due, expire ended leases."""

import frappe
from frappe import _
from frappe.utils import add_days, add_months, getdate, today

MONTHS = {"Month": 1, "Quarter": 3, "Half-year": 6, "Year": 12}


def set_unit_vacant(unit, lease):
    if frappe.db.get_value("Property Unit", unit, "current_lease") == lease:
        frappe.db.set_value("Property Unit", unit, {
            "status": "Vacant", "current_lease": None, "current_tenant": None,
        })


def daily():
    expire_ended_leases()
    create_due_lease_invoices()


def expire_ended_leases():
    for name in frappe.get_all(
        "Lease", filters={"docstatus": 1, "status": "Active", "end_date": ["<", today()]}, pluck="name"
    ):
        lease = frappe.get_doc("Lease", name)
        lease.db_set("status", "Expired")
        lease.db_set("next_invoice_date", None)
        set_unit_vacant(lease.property_unit, lease.name)
        lease.add_comment("Info", _("Lease expired on {0}").format(lease.end_date))
    frappe.db.commit()


def create_due_lease_invoices():
    """Draft one invoice per lease whose next invoice date has arrived.

    Drafts (not submitted) so the accounts team can review before sending.
    """
    leases = frappe.get_all(
        "Lease",
        filters={"docstatus": 1, "status": "Active", "next_invoice_date": ["<=", today()]},
        pluck="name",
    )
    for name in leases:
        # Catch up on missed periods (e.g. a lease entered after its start date), max 24 at a time
        for _i in range(24):
            lease = frappe.get_doc("Lease", name)
            if not lease.next_invoice_date or getdate(lease.next_invoice_date) > getdate(today()):
                break
            try:
                make_lease_invoice(lease)
                frappe.db.commit()
            except Exception:
                frappe.db.rollback()
                frappe.log_error(title=f"Lease invoice failed: {name}")
                break


def make_lease_invoice(lease):
    period_start = getdate(lease.next_invoice_date)
    period_end = min(
        add_days(add_months(period_start, MONTHS.get(lease.billing_frequency, 12)), -1),
        getdate(lease.end_date),
    )
    period = _("{0} to {1}").format(frappe.format(period_start, "Date"), frappe.format(period_end, "Date"))
    unit_name = frappe.db.get_value("Property Unit", lease.property_unit, "unit_name")

    si = frappe.new_doc("Sales Invoice")
    si.company = lease.company
    si.customer = lease.tenant
    si.set_posting_time = 1
    si.posting_date = period_start
    si.due_date = period_start
    si.remarks = _("Lease {0}, {1}, {2}").format(lease.name, unit_name, period)
    if lease.taxes_and_charges:
        si.taxes_and_charges = lease.taxes_and_charges
    si.append("items", {
        "item_code": lease.rent_item, "qty": 1, "rate": lease.rent_amount,
        "description": _("Rent: {0} ({1}), {2}").format(unit_name, lease.property, period),
    })
    if lease.service_charge_amount and lease.service_charge_item:
        si.append("items", {
            "item_code": lease.service_charge_item, "qty": 1, "rate": lease.service_charge_amount,
            "description": _("Service charge: {0}, {1}").format(unit_name, period),
        })
    if frappe.get_meta("Sales Invoice").has_field("business_line") and frappe.db.exists("Business Line", "Real Estate"):
        si.business_line = "Real Estate"
    si.set_missing_values()
    if lease.taxes_and_charges:
        si.set_taxes()
    si.insert(ignore_permissions=True)

    next_date = add_days(period_end, 1)
    lease.db_set("next_invoice_date", next_date if next_date <= getdate(lease.end_date) else None)
    return si.name
