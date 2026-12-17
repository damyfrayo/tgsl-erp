"""Coworking: memberships, meeting room hours, charges, invoicing, renewals and Wi-Fi status."""

import frappe
from frappe import _
from frappe.utils import add_days, add_months, flt, getdate, today

from group_erp.real_estate import MONTHS

RENEWAL_NOTICE_DAYS = 30


def period_end(start, frequency, hard_end=None):
    end = add_days(add_months(getdate(start), MONTHS.get(frequency, 1)), -1)
    return min(end, getdate(hard_end)) if hard_end else end


# ------------------------------------------------------------------ office space
def occupy_space(membership):
    if not membership.office_space:
        return
    frappe.db.set_value("Office Space", membership.office_space, {
        "status": "Occupied",
        "customer": membership.member,
        "occupied_from": membership.start_date,
        "occupied_until": membership.end_date,
    })


def free_space(membership):
    if not membership.office_space:
        return
    if frappe.db.get_value("Office Space", membership.office_space, "customer") == membership.member:
        frappe.db.set_value("Office Space", membership.office_space, {
            "status": "Available", "customer": None, "subscription": None,
            "occupied_from": None, "occupied_until": None,
        })


def end_membership(membership, status):
    membership.db_set("status", status)
    membership.db_set("next_invoice_date", None)
    if membership.wifi_access in ("Active", "To activate"):
        membership.db_set("wifi_access", "To revoke")
    free_space(membership)


# --------------------------------------------------------------------- daily jobs
def daily():
    renew_or_expire_memberships()
    send_renewal_reminders()
    create_due_membership_invoices()


def renew_or_expire_memberships():
    for name in frappe.get_all(
        "Coworking Membership", filters={"docstatus": 1, "status": "Active", "end_date": ["<", today()]}, pluck="name"
    ):
        m = frappe.get_doc("Coworking Membership", name)
        if m.auto_renew:
            new_end = period_end(add_days(m.end_date, 1), m.billing_frequency)
            m.db_set("end_date", new_end)
            m.db_set("renewal_reminder_sent", 0)
            if not m.next_invoice_date:
                m.db_set("next_invoice_date", add_days(m.end_date, 1))
            if m.office_space:
                frappe.db.set_value("Office Space", m.office_space, "occupied_until", new_end)
            m.add_comment("Info", _("Renewed automatically until {0}").format(frappe.format(new_end, "Date")))
        else:
            end_membership(m, "Expired")
            m.add_comment("Info", _("Membership expired on {0}").format(frappe.format(m.end_date, "Date")))
    frappe.db.commit()


def send_renewal_reminders():
    notice_date = add_days(today(), RENEWAL_NOTICE_DAYS)
    for m in frappe.get_all(
        "Coworking Membership",
        filters={"docstatus": 1, "status": "Active", "auto_renew": 0, "renewal_reminder_sent": 0,
                 "end_date": ["<=", notice_date]},
        fields=["name", "member", "end_date", "owner"],
    ):
        frappe.get_doc({
            "doctype": "ToDo",
            "allocated_to": m.owner,
            "reference_type": "Coworking Membership",
            "reference_name": m.name,
            "date": m.end_date,
            "description": _("Membership for {0} ends on {1}. Contact them about renewal.").format(
                m.member, frappe.format(m.end_date, "Date")),
        }).insert(ignore_permissions=True)
        frappe.db.set_value("Coworking Membership", m.name, "renewal_reminder_sent", 1)
    frappe.db.commit()


def create_due_membership_invoices():
    names = frappe.get_all(
        "Coworking Membership",
        filters={"docstatus": 1, "status": "Active", "next_invoice_date": ["<=", today()]},
        pluck="name",
    )
    for name in names:
        for _i in range(24):  # catch up on missed periods, max 24 at a time
            m = frappe.get_doc("Coworking Membership", name)
            if not m.next_invoice_date or getdate(m.next_invoice_date) > getdate(today()):
                break
            try:
                make_membership_invoice(m)
                frappe.db.commit()
            except Exception:
                frappe.db.rollback()
                frappe.log_error(title=f"Membership invoice failed: {name}")
                break


def make_membership_invoice(m):
    """Draft one invoice: plan fee, recurring add-ons and unbilled one-off charges."""
    start = getdate(m.next_invoice_date)
    end = period_end(start, m.billing_frequency, m.end_date if not m.auto_renew else None)
    period = _("{0} to {1}").format(frappe.format(start, "Date"), frappe.format(end, "Date"))
    plan = frappe.get_cached_doc("Membership Plan", m.plan)

    si = frappe.new_doc("Sales Invoice")
    si.company = m.company
    si.customer = m.member
    si.set_posting_time = 1
    si.posting_date = start
    si.due_date = start
    si.remarks = _("Coworking membership {0}, {1}").format(m.name, period)
    if m.taxes_and_charges:
        si.taxes_and_charges = m.taxes_and_charges
    si.append("items", {
        "item_code": plan.item, "qty": 1, "rate": m.price,
        "description": _("{0} membership, {1}").format(plan.plan_name, period),
    })
    for a in m.addons:
        si.append("items", {
            "item_code": a.item, "qty": a.qty, "rate": a.rate,
            "description": "{0}, {1}".format(a.description or a.item, period),
        })

    charges = frappe.get_all(
        "Coworking Charge",
        filters={"membership": m.name, "sales_invoice": ["is", "not set"], "date": ["<", start]},
        fields=["name", "item", "description", "qty", "rate", "date"],
    )
    for c in charges:
        si.append("items", {
            "item_code": c.item, "qty": c.qty, "rate": c.rate,
            "description": "{0} ({1})".format(c.description or c.item, frappe.format(c.date, "Date")),
        })

    if frappe.get_meta("Sales Invoice").has_field("business_line") and frappe.db.exists("Business Line", "Shared Office Space"):
        si.business_line = "Shared Office Space"
    si.set_missing_values()
    if m.taxes_and_charges:
        si.set_taxes()
    si.insert(ignore_permissions=True)

    for c in charges:
        frappe.db.set_value("Coworking Charge", c.name, "sales_invoice", si.name)

    next_date = add_days(end, 1)
    m.db_set("period_start", start)
    m.db_set("meeting_hours_used", 0)
    m.db_set("next_invoice_date", next_date if (m.auto_renew or next_date <= getdate(m.end_date)) else None)
    return si.name


# ----------------------------------------------------------------- meeting rooms
def hours_remaining(membership_name, exclude_booking=None):
    m = frappe.db.get_value(
        "Coworking Membership", membership_name,
        ["included_meeting_hours", "meeting_hours_used"], as_dict=True,
    )
    used = flt(m.meeting_hours_used)
    if exclude_booking:
        used -= flt(frappe.db.get_value("Meeting Room Booking", exclude_booking, "included_hours_used"))
    return max(flt(m.included_meeting_hours) - used, 0)
