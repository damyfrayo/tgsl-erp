"""Partner jobs: documents issued in the name of an Executing Entity."""

import frappe
from frappe import _
from frappe.utils import getdate, today

# Document type -> code used in the partner's own numbering, e.g. ABC-SINV-.YYYY.-.####
SERIES_CODES = {
    "Quotation": "QTN",
    "Sales Order": "SO",
    "Delivery Note": "DN",
    "Sales Invoice": "SINV",
    "Purchase Order": "PO",
}


def series_for(code, doctype):
    return f"{code}-{SERIES_CODES[doctype]}-.YYYY.-.####"


def fill_from_project(doc, method=None):
    """Copy the Executing Entity from the linked project if the document has none."""
    if not doc.meta.has_field("executing_entity") or doc.get("executing_entity"):
        return
    project = doc.get("project")
    if not project:
        return
    entity = frappe.db.get_value("Project", project, "executing_entity")
    if entity:
        doc.executing_entity = entity


def set_partner_naming_series(doc, method=None):
    """Give partner documents the partner's own number sequence."""
    if doc.doctype not in SERIES_CODES:
        return
    fill_from_project(doc)
    entity = doc.get("executing_entity")
    if not entity:
        return
    code = frappe.db.get_value("Executing Entity", entity, "code")
    if code:
        doc.naming_series = series_for(code, doc.doctype)


def validate_executing_entity(doc, method=None):
    if not doc.meta.has_field("executing_entity"):
        return
    fill_from_project(doc)
    entity_name = doc.get("executing_entity")
    if not entity_name:
        return

    project = doc.get("project")
    if project:
        project_entity = frappe.db.get_value("Project", project, "executing_entity")
        if project_entity and project_entity != entity_name:
            frappe.throw(
                _("Executing Entity must be {0}, as set on Project {1}.").format(
                    frappe.bold(project_entity), frappe.bold(project)
                )
            )

    entity = frappe.get_cached_doc("Executing Entity", entity_name)

    if doc.docstatus == 0 and not entity.active:
        frappe.throw(_("Executing Entity {0} is inactive.").format(frappe.bold(entity_name)))

    doc_date = getdate(doc.get("posting_date") or doc.get("transaction_date") or today())
    if entity.authorization_expiry and getdate(entity.authorization_expiry) < doc_date:
        frappe.throw(
            _("The authorization letter for {0} expired on {1}. Upload a renewed letter on the Executing Entity first.").format(
                frappe.bold(entity_name), frappe.format(entity.authorization_expiry, "Date")
            )
        )

    company = doc.get("company")
    if company and entity.managing_company and company != entity.managing_company:
        frappe.throw(
            _("{0} jobs are managed by {1}. Change the Company on this document to {1}.").format(
                frappe.bold(entity_name), frappe.bold(entity.managing_company)
            )
        )
