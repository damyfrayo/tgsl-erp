import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import get_datetime


class VisitorLog(Document):
    def validate(self):
        if self.check_out and get_datetime(self.check_out) < get_datetime(self.check_in):
            frappe.throw(_("Check-out must be after check-in."))
