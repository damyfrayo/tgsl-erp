import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import flt, getdate


class StaffAllocation(Document):
    def validate(self):
        if self.to_date and getdate(self.to_date) < getdate(self.from_date):
            frappe.throw(_("'Until' must be on or after 'From'."))

        seen = set()
        for row in self.allocations:
            key = (row.company, row.project or "")
            if key in seen:
                frappe.throw(_("Row {0}: {1} is listed twice.").format(row.idx, row.company))
            seen.add(key)

        self.total_percentage = sum(flt(r.percentage) for r in self.allocations)
        if abs(self.total_percentage - 100) > 0.01:
            frappe.throw(_("The shares must add up to 100%. They add up to {0}%.").format(
                flt(self.total_percentage, 2)))

        self.check_overlap()

    def check_overlap(self):
        """Only one allocation per employee may cover any given date."""
        others = frappe.get_all(
            "Staff Allocation",
            filters={"employee": self.employee, "name": ["!=", self.name]},
            fields=["name", "from_date", "to_date"],
        )
        start = getdate(self.from_date)
        end = getdate(self.to_date) if self.to_date else getdate("9999-12-31")
        for o in others:
            o_start = getdate(o.from_date)
            o_end = getdate(o.to_date) if o.to_date else getdate("9999-12-31")
            if start <= o_end and o_start <= end:
                frappe.throw(_("{0} already has allocation {1} covering these dates.").format(
                    self.employee_name or self.employee, o.name))
