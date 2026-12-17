import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import getdate, today

from group_erp.real_estate import set_unit_vacant


class Lease(Document):
    def validate(self):
        if getdate(self.end_date) <= getdate(self.start_date):
            frappe.throw(_("End date must be after the start date."))
        if self.docstatus == 0:
            self.status = "Draft"
        self.check_overlap()

    def check_overlap(self):
        clash = frappe.db.sql(
            """select name from `tabLease`
            where docstatus = 1 and status = 'Active' and property_unit = %s and name != %s
                and start_date <= %s and end_date >= %s limit 1""",
            (self.property_unit, self.name or "", self.end_date, self.start_date),
        )
        if clash:
            frappe.throw(_("Unit is already let under Lease {0} for part of this period.").format(clash[0][0]))

    def on_submit(self):
        status = "Expired" if getdate(self.end_date) < getdate(today()) else "Active"
        self.db_set("status", status)
        self.db_set("next_invoice_date", self.start_date)
        if status == "Active":
            frappe.db.set_value("Property Unit", self.property_unit, {
                "status": "Let", "current_lease": self.name, "current_tenant": self.tenant,
            })

    def on_cancel(self):
        self.db_set("status", "Cancelled")
        set_unit_vacant(self.property_unit, self.name)


@frappe.whitelist()
def terminate(lease, termination_date=None):
    doc = frappe.get_doc("Lease", lease)
    doc.check_permission("submit")
    if doc.docstatus != 1 or doc.status != "Active":
        frappe.throw(_("Only an active lease can be terminated."))
    doc.db_set("status", "Terminated")
    doc.db_set("end_date", termination_date or today())
    doc.db_set("next_invoice_date", None)
    set_unit_vacant(doc.property_unit, doc.name)
    doc.add_comment("Info", _("Lease terminated on {0}").format(termination_date or today()))
