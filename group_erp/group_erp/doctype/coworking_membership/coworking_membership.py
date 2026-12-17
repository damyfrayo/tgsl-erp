import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import getdate, today

from group_erp.coworking import end_membership, occupy_space


class CoworkingMembership(Document):
    def validate(self):
        if getdate(self.end_date) < getdate(self.start_date):
            frappe.throw(_("End date must be on or after the start date."))
        if self.docstatus == 0:
            self.status = "Draft"
        plan = frappe.get_cached_doc("Membership Plan", self.plan)
        if not plan.active and self.docstatus == 0:
            frappe.throw(_("Plan {0} is no longer active.").format(self.plan))
        if self.docstatus == 0:
            self.wifi_access = "To activate" if plan.wifi_included else "Not included"
        self.validate_space()

    def validate_space(self):
        if not self.office_space:
            return
        space = frappe.db.get_value("Office Space", self.office_space,
                                    ["company", "space_type", "status", "customer"], as_dict=True)
        if space.company != self.company:
            frappe.throw(_("Space {0} belongs to {1}, not {2}.").format(self.office_space, space.company, self.company))
        if space.space_type == "Meeting Room":
            frappe.throw(_("Meeting rooms are booked by the hour, not assigned to a membership."))
        clash = frappe.db.sql(
            """select name from `tabCoworking Membership`
            where docstatus = 1 and status = 'Active' and office_space = %s and name != %s
                and start_date <= %s and end_date >= %s limit 1""",
            (self.office_space, self.name or "", self.end_date, self.start_date),
        )
        if clash:
            frappe.throw(_("Space {0} is already assigned under membership {1}.").format(self.office_space, clash[0][0]))

    def on_submit(self):
        if getdate(self.end_date) < getdate(today()):
            self.db_set("status", "Expired")
            return
        self.db_set("status", "Active")
        self.db_set("next_invoice_date", self.start_date)
        self.db_set("period_start", self.start_date)
        occupy_space(self)

    def on_cancel(self):
        end_membership(self, "Cancelled")


@frappe.whitelist()
def terminate(membership, termination_date=None):
    doc = frappe.get_doc("Coworking Membership", membership)
    doc.check_permission("submit")
    if doc.docstatus != 1 or doc.status != "Active":
        frappe.throw(_("Only an active membership can be terminated."))
    doc.db_set("end_date", termination_date or today())
    doc.db_set("auto_renew", 0)
    end_membership(doc, "Terminated")
    doc.add_comment("Info", _("Membership terminated on {0}").format(termination_date or today()))
