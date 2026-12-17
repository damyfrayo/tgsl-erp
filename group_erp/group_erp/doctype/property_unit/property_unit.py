import frappe
from frappe import _
from frappe.model.document import Document


class PropertyUnit(Document):
    def validate(self):
        if self.status == "Let" and not self.current_lease:
            frappe.throw(_("A unit is marked Let automatically when a lease is submitted. Submit a Lease instead."))
