"""Partner Settlement: work out what is owed to a partner and book the group's fee.

Billed  = net amounts of partner sales invoices credited to the Partner billings clearing account
Costs   = partner purchase invoices debited to the Partner costs clearing account
Fee     = % of billed (or a fixed amount)
Net due = billed - costs - fee

On submit a Journal Entry moves the fee: Dr Partner billings clearing, Cr Partner fee income.
"""

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import flt, getdate


class PartnerSettlement(Document):
    def onload(self):
        if self.docstatus == 0 and self.executing_entity and not self.fee_percent:
            self.fee_percent = frappe.db.get_value("Executing Entity", self.executing_entity, "default_fee_percent")

    def validate(self):
        if getdate(self.to_date) < getdate(self.from_date):
            frappe.throw(_("'To' must be on or after 'From'."))
        managing = frappe.db.get_value("Executing Entity", self.executing_entity, "managing_company")
        if managing and managing != self.company:
            frappe.throw(_("{0} is managed by {1}.").format(self.executing_entity, managing))
        if not self.fee_percent and self.fee_basis == "Percent of billings":
            self.fee_percent = flt(frappe.db.get_value("Executing Entity", self.executing_entity, "default_fee_percent"))
        self.calculate()
        self.check_overlap()

    def accounts(self):
        acc = frappe.db.get_value(
            "Company", self.company,
            ["partner_clearing_account", "partner_cost_account", "partner_fee_income_account"],
            as_dict=True,
        ) or frappe._dict()
        if not acc.partner_clearing_account:
            frappe.throw(_("Set 'Partner billings clearing account' on Company {0}.").format(self.company))
        return acc

    def calculate(self):
        acc = self.accounts()
        params = {
            "company": self.company, "entity": self.executing_entity,
            "from": self.from_date, "to": self.to_date,
        }
        params["account"] = acc.partner_clearing_account
        self.billed_amount = flt(frappe.db.sql(
            """select sum(credit - debit) from `tabGL Entry`
            where is_cancelled = 0 and company = %(company)s and executing_entity = %(entity)s
                and account = %(account)s and voucher_type = 'Sales Invoice'
                and posting_date between %(from)s and %(to)s""", params)[0][0], 2)

        self.costs_amount = 0
        if acc.partner_cost_account:
            params["account"] = acc.partner_cost_account
            self.costs_amount = flt(frappe.db.sql(
                """select sum(debit - credit) from `tabGL Entry`
                where is_cancelled = 0 and company = %(company)s and executing_entity = %(entity)s
                    and account = %(account)s and voucher_type = 'Purchase Invoice'
                    and posting_date between %(from)s and %(to)s""", params)[0][0], 2)

        if self.fee_basis == "Percent of billings":
            self.fee_amount = flt(self.billed_amount * flt(self.fee_percent) / 100, 2)
        self.net_due_to_partner = flt(self.billed_amount - self.costs_amount - flt(self.fee_amount), 2)

    def check_overlap(self):
        clash = frappe.db.sql(
            """select name from `tabPartner Settlement`
            where docstatus = 1 and company = %s and executing_entity = %s and name != %s
                and from_date <= %s and to_date >= %s limit 1""",
            (self.company, self.executing_entity, self.name or "", self.to_date, self.from_date),
        )
        if clash:
            frappe.throw(_("Partner Settlement {0} already covers part of this period.").format(clash[0][0]))

    def on_submit(self):
        if flt(self.fee_amount) <= 0:
            return
        acc = self.accounts()
        if not acc.partner_fee_income_account:
            frappe.throw(_("Set 'Partner fee income account' on Company {0}.").format(self.company))
        je = frappe.new_doc("Journal Entry")
        je.voucher_type = "Journal Entry"
        je.company = self.company
        je.posting_date = self.posting_date
        je.user_remark = _("Group fee on {0} jobs, {1} to {2} ({3})").format(
            self.executing_entity, self.from_date, self.to_date, self.name)
        common = {"executing_entity": self.executing_entity}
        je.append("accounts", dict(common, account=acc.partner_clearing_account,
                                   debit_in_account_currency=self.fee_amount))
        je.append("accounts", dict(common, account=acc.partner_fee_income_account,
                                   credit_in_account_currency=self.fee_amount))
        je.insert()
        je.submit()
        self.db_set("journal_entry", je.name)

    def on_cancel(self):
        if self.journal_entry and frappe.db.get_value("Journal Entry", self.journal_entry, "docstatus") == 1:
            frappe.get_doc("Journal Entry", self.journal_entry).cancel()


@frappe.whitelist()
def default_fee(executing_entity):
    return flt(frappe.db.get_value("Executing Entity", executing_entity, "default_fee_percent"))
