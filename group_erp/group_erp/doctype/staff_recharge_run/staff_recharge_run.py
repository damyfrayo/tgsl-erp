"""Monthly staff recharge between group companies.

Sources, for staff employed by `employing_company`:
  1. Timesheet rows on projects owned by another company (hours x hourly cost)
  2. Staff Allocation rows pointing to another company (monthly cost x share x part of period)
     - employees with an allocation in the period are recharged by allocation only
  3. Expense Claims on projects owned by another company (at cost, no markup)

On submit, one inter-company Sales Invoice is created and submitted per receiving
company, plus a draft Purchase Invoice in that company for its finance team to review.
"""

from collections import defaultdict

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import add_days, date_diff, flt, getdate


class StaffRechargeRun(Document):
    def validate(self):
        if getdate(self.to_date) < getdate(self.from_date):
            frappe.throw(_("'To' must be on or after 'From'."))
        self.check_overlapping_runs()
        self.calculate_totals()

    def check_overlapping_runs(self):
        clash = frappe.db.sql(
            """select name from `tabStaff Recharge Run`
            where docstatus = 1 and employing_company = %s and name != %s
                and from_date <= %s and to_date >= %s limit 1""",
            (self.employing_company, self.name or "", self.to_date, self.from_date),
        )
        if clash:
            frappe.throw(_("Staff Recharge Run {0} already covers part of this period for {1}.").format(
                clash[0][0], self.employing_company))

    def calculate_totals(self):
        markup = flt(self.markup_percent) / 100
        for line in self.lines:
            if line.source == "Timesheet":
                line.cost_amount = flt(flt(line.hours) * flt(line.rate), 2)
            if line.source in ("Timesheet", "Staff Allocation"):
                line.markup_amount = flt(flt(line.cost_amount) * markup, 2)
            else:
                line.markup_amount = 0
            line.amount = flt(flt(line.cost_amount) + flt(line.markup_amount), 2)
            if line.receiving_company == self.employing_company:
                frappe.throw(_("Row {0}: the receiving company cannot be the employing company.").format(line.idx))
        self.total_amount = flt(sum(flt(l.amount) for l in self.lines), 2)

    # ------------------------------------------------------------------ gather
    @frappe.whitelist()
    def get_lines(self):
        """Fill the lines table from timesheets, allocations and expense claims."""
        self.check_permission("write")
        self.set("lines", [])
        allocated_employees = self.add_allocation_lines()
        self.add_timesheet_lines(skip_employees=allocated_employees)
        self.add_expense_lines()
        self.calculate_totals()
        self.save()
        if not self.lines:
            frappe.msgprint(_("Nothing to recharge for this company and period."))
        return len(self.lines)

    def period_days(self):
        return date_diff(self.to_date, self.from_date) + 1

    def monthly_cost(self, employee):
        cost = flt(frappe.db.get_value("Employee", employee, "recharge_monthly_cost"))
        if not cost and frappe.get_meta("Employee").has_field("ctc"):
            cost = flt(frappe.db.get_value("Employee", employee, "ctc")) / 12
        return cost

    def add_allocation_lines(self):
        allocations = frappe.db.sql(
            """select name, employee, employee_name, from_date, to_date
            from `tabStaff Allocation`
            where employing_company = %(company)s and from_date <= %(to)s
                and (to_date is null or to_date >= %(from)s)""",
            {"company": self.employing_company, "from": self.from_date, "to": self.to_date},
            as_dict=True,
        )
        employees, missing = set(), []
        for a in allocations:
            start = max(getdate(a.from_date), getdate(self.from_date))
            end = min(getdate(a.to_date), getdate(self.to_date)) if a.to_date else getdate(self.to_date)
            share_of_period = (date_diff(end, start) + 1) / self.period_days()
            monthly = self.monthly_cost(a.employee)
            if not monthly:
                missing.append(a.employee_name or a.employee)
                continue
            employees.add(a.employee)
            for row in frappe.get_doc("Staff Allocation", a.name).allocations:
                if row.company == self.employing_company:
                    continue
                self.append("lines", {
                    "employee": a.employee,
                    "employee_name": a.employee_name,
                    "source": "Staff Allocation",
                    "receiving_company": row.company,
                    "project": row.project,
                    "executing_entity": project_entity(row.project),
                    "cost_amount": flt(monthly * flt(row.percentage) / 100 * share_of_period, 2),
                    "reference_doctype": "Staff Allocation",
                    "reference_name": a.name,
                    "reference_detail": row.name,
                })
        if missing:
            frappe.throw(_("Set 'Monthly cost for recharge' on these employees first: {0}").format(", ".join(missing)))
        return employees

    def add_timesheet_lines(self, skip_employees):
        rows = frappe.db.sql(
            """select td.name as detail, ts.name as timesheet, ts.employee, ts.employee_name,
                td.project, td.hours, td.costing_rate, p.company as receiving_company
            from `tabTimesheet Detail` td
            join `tabTimesheet` ts on ts.name = td.parent
            join `tabEmployee` e on e.name = ts.employee
            join `tabProject` p on p.name = td.project
            where ts.docstatus = 1 and e.company = %(company)s and p.company != %(company)s
                and td.hours > 0 and date(td.from_time) between %(from)s and %(to)s
                and td.name not in (
                    select l.reference_detail from `tabStaff Recharge Line` l
                    join `tabStaff Recharge Run` r on r.name = l.parent
                    where r.docstatus = 1 and l.reference_doctype = 'Timesheet'
                        and l.reference_detail is not null)""",
            {"company": self.employing_company, "from": self.from_date, "to": self.to_date},
            as_dict=True,
        )
        missing = set()
        hours_per_month = flt(self.standard_hours_per_month) or 160
        for r in rows:
            if r.employee in skip_employees:
                continue
            rate = flt(r.costing_rate)
            if not rate:
                monthly = self.monthly_cost(r.employee)
                rate = flt(monthly / hours_per_month, 2) if monthly else 0
            if not rate:
                missing.add(r.employee_name or r.employee)
                continue
            self.append("lines", {
                "employee": r.employee,
                "employee_name": r.employee_name,
                "source": "Timesheet",
                "receiving_company": r.receiving_company,
                "project": r.project,
                "executing_entity": project_entity(r.project),
                "hours": flt(r.hours, 2),
                "rate": rate,
                "reference_doctype": "Timesheet",
                "reference_name": r.timesheet,
                "reference_detail": r.detail,
            })
        if missing:
            frappe.throw(_("No hourly cost for: {0}. Set an Activity Cost or 'Monthly cost for recharge' on the employee.").format(
                ", ".join(sorted(missing))))

    def add_expense_lines(self):
        claims = frappe.db.sql(
            """select ec.name, ec.employee, ec.employee_name, ec.project, ec.total_sanctioned_amount,
                p.company as receiving_company
            from `tabExpense Claim` ec
            join `tabProject` p on p.name = ec.project
            where ec.docstatus = 1 and ec.company = %(company)s and p.company != %(company)s
                and ec.posting_date between %(from)s and %(to)s
                and ec.name not in (
                    select l.reference_name from `tabStaff Recharge Line` l
                    join `tabStaff Recharge Run` r on r.name = l.parent
                    where r.docstatus = 1 and l.reference_doctype = 'Expense Claim')""",
            {"company": self.employing_company, "from": self.from_date, "to": self.to_date},
            as_dict=True,
        )
        for c in claims:
            self.append("lines", {
                "employee": c.employee,
                "employee_name": c.employee_name,
                "source": "Expense Claim",
                "receiving_company": c.receiving_company,
                "project": c.project,
                "executing_entity": project_entity(c.project),
                "cost_amount": flt(c.total_sanctioned_amount, 2),
                "reference_doctype": "Expense Claim",
                "reference_name": c.name,
            })

    # ---------------------------------------------------------------- invoice
    def before_submit(self):
        if not self.lines:
            frappe.throw(_("There is nothing to recharge. Click 'Get lines to recharge' first."))

    def on_submit(self):
        by_company = defaultdict(list)
        for line in self.lines:
            if flt(line.amount):
                by_company[line.receiving_company].append(line)

        for company, lines in by_company.items():
            customer = internal_customer_for(company, self.employing_company)
            si = frappe.new_doc("Sales Invoice")
            si.company = self.employing_company
            si.customer = customer
            si.set_posting_time = 1
            si.posting_date = self.to_date
            si.due_date = add_days(self.to_date, 30)
            si.remarks = _("Staff recharge {0} for {1} to {2}").format(self.name, self.from_date, self.to_date)
            for line in lines:
                what = _("{0} h").format(flt(line.hours, 2)) if line.source == "Timesheet" else line.source
                item = {
                    "item_code": self.recharge_item,
                    "qty": 1,
                    "rate": line.amount,
                    "description": _("Staff recharge {0} to {1}: {2} ({3})").format(
                        self.from_date, self.to_date, line.employee_name or line.employee, what),
                    "project": line.project,
                }
                si.append("items", item)
            si.set_missing_values()
            si.insert()
            si.submit()

            purchase_invoice = None
            try:
                from erpnext.accounts.doctype.sales_invoice.sales_invoice import (
                    make_inter_company_purchase_invoice,
                )
                pi = make_inter_company_purchase_invoice(si.name)
                pi.insert()
                purchase_invoice = pi.name
            except Exception:
                frappe.log_error(title=f"Staff recharge {self.name}: draft bill for {company}")
                frappe.msgprint(
                    _("Invoice {0} was created, but the matching bill in {1} could not be drafted automatically. Create it from the invoice (Create → Purchase Invoice). Details are in the Error Log.").format(
                        si.name, company),
                    indicator="orange",
                )

            row = self.append("invoices", {
                "receiving_company": company,
                "sales_invoice": si.name,
                "purchase_invoice": purchase_invoice,
                "amount": si.grand_total,
            })
            row.db_insert()

    def on_cancel(self):
        for row in self.invoices:
            if row.purchase_invoice and frappe.db.exists("Purchase Invoice", row.purchase_invoice):
                if frappe.db.get_value("Purchase Invoice", row.purchase_invoice, "docstatus") == 1:
                    frappe.throw(_("Cancel bill {0} in {1} first.").format(row.purchase_invoice, row.receiving_company))
                frappe.delete_doc("Purchase Invoice", row.purchase_invoice)
            if row.sales_invoice and frappe.db.get_value("Sales Invoice", row.sales_invoice, "docstatus") == 1:
                frappe.get_doc("Sales Invoice", row.sales_invoice).cancel()


def project_entity(project):
    if not project:
        return None
    return frappe.db.get_value("Project", project, "executing_entity")


def internal_customer_for(receiving_company, selling_company):
    customer = frappe.db.get_value(
        "Customer",
        {"is_internal_customer": 1, "represents_company": receiving_company, "disabled": 0},
        "name",
    )
    if not customer:
        frappe.throw(_(
            "No internal customer represents {0}. Create a Customer for {0}, tick 'Is Internal Customer', "
            "set 'Represents Company' to {0} and allow it to transact with {1}."
        ).format(frappe.bold(receiving_company), frappe.bold(selling_company)))
    return customer
