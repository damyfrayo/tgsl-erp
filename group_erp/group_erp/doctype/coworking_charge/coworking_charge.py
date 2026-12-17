import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import flt


class CoworkingCharge(Document):
    def validate(self):
        self.amount = flt(flt(self.qty) * flt(self.rate), 2)
        if self.is_new() or not self.sales_invoice:
            status = frappe.db.get_value("Coworking Membership", self.membership, ["docstatus", "status"], as_dict=True)
            if status.docstatus != 1 or status.status != "Active":
                frappe.throw(_("Membership {0} is not active.").format(self.membership))
        elif self.has_value_changed("amount"):
            frappe.throw(_("This charge is already on invoice {0} and cannot be changed.").format(self.sales_invoice))

    def on_trash(self):
        if self.sales_invoice:
            frappe.throw(_("This charge is already on invoice {0}.").format(self.sales_invoice))
