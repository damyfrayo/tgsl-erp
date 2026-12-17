import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import getdate


class OfficeSpace(Document):
    def validate(self):
        if self.status in ("Occupied", "Reserved") and not self.customer:
            frappe.throw(_("Select the customer for an occupied or reserved space."))
        if self.status == "Available":
            self.customer = None
            self.subscription = None
            self.occupied_from = None
            self.occupied_until = None
        if self.occupied_from and self.occupied_until and getdate(self.occupied_until) < getdate(self.occupied_from):
            frappe.throw(_("'Until' must be on or after 'From'."))
