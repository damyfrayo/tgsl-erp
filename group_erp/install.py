"""Setup that runs on install and on every migrate (safe to repeat)."""

import frappe
from frappe.custom.doctype.custom_field.custom_field import create_custom_fields

DEFAULT_BUSINESS_LINES = [
    "IT Support",
    "IT Consultancy",
    "System Integration",
    "Enterprise Solution Architecture",
    "IT Supplies",
    "General Contracting",
    "Managed Services (MSP)",
    "Managed Customer Experience Center",
    "Shared Office Space",
    "Real Estate",
]

ACCOUNTING_DIMENSIONS = ["Business Line", "Executing Entity"]


def after_install():
    setup()


def after_migrate():
    setup()


def setup():
    create_business_lines()
    create_accounting_dimensions()
    create_project_fields()
    create_company_and_employee_fields()
    frappe.db.commit()


def create_business_lines():
    for name in DEFAULT_BUSINESS_LINES:
        if not frappe.db.exists("Business Line", name):
            frappe.get_doc({"doctype": "Business Line", "business_line_name": name}).insert(
                ignore_permissions=True
            )


def create_accounting_dimensions():
    """Tag every ledger entry with Business Line and Executing Entity.

    ERPNext adds the dimension field to all accounting transactions
    (invoices, orders, payments, journals, GL Entry) automatically.
    """
    for dt in ACCOUNTING_DIMENSIONS:
        if frappe.db.exists("Accounting Dimension", {"document_type": dt}):
            continue
        frappe.get_doc(
            {"doctype": "Accounting Dimension", "document_type": dt, "label": dt}
        ).insert(ignore_permissions=True)


def create_project_fields():
    """Executing Entity and Business Line on Project and Opportunity.

    Documents linked to a project take their Executing Entity from it.
    """
    fields = {
        "Project": [
            {
                "fieldname": "executing_entity",
                "label": "Executing Entity (partner)",
                "fieldtype": "Link",
                "options": "Executing Entity",
                "insert_after": "company",
                "description": "Leave blank for the group's own work. Documents for this project are issued in this partner's name.",
            },
            {
                "fieldname": "business_line",
                "label": "Business Line",
                "fieldtype": "Link",
                "options": "Business Line",
                "insert_after": "executing_entity",
            },
        ],
        "Opportunity": [
            {
                "fieldname": "executing_entity",
                "label": "Executing Entity (partner)",
                "fieldtype": "Link",
                "options": "Executing Entity",
                "insert_after": "company",
            },
            {
                "fieldname": "business_line",
                "label": "Business Line",
                "fieldtype": "Link",
                "options": "Business Line",
                "insert_after": "executing_entity",
            },
        ],
    }
    # update=False keeps fields that the accounting dimension already created
    create_custom_fields(fields, ignore_validate=True, update=False)


def create_company_and_employee_fields():
    account = lambda fieldname, label, account_type, after, description: {
        "fieldname": fieldname, "label": label, "fieldtype": "Link", "options": "Account",
        "insert_after": after, "description": description,
    }
    fields = {
        "Company": [
            {"fieldname": "partner_accounts_section", "label": "Partner accounts (Group ERP)",
             "fieldtype": "Section Break", "insert_after": "default_payable_account", "collapsible": 1},
            account("partner_receivable_account", "Partner receivable account", "Receivable",
                    "partner_accounts_section", "Receivable account for invoices issued in partners' names"),
            account("partner_clearing_account", "Partner billings clearing account", "",
                    "partner_receivable_account", "Liability account that takes the income side of partner invoices"),
            {"fieldname": "partner_accounts_cb", "fieldtype": "Column Break", "insert_after": "partner_clearing_account"},
            account("partner_vat_account", "VAT collected for partners account", "Tax",
                    "partner_accounts_cb", "Output VAT on partner invoices, kept apart from the company's own VAT"),
            account("partner_cost_account", "Partner costs clearing account", "",
                    "partner_vat_account", "Takes the cost side of bills raised for partner jobs"),
            account("partner_fee_income_account", "Partner fee income account", "",
                    "partner_cost_account", "Income account for the group's fee on partner jobs (Partner Settlement)"),
        ],
        "Employee": [
            {"fieldname": "recharge_monthly_cost", "label": "Monthly cost for recharge",
             "fieldtype": "Currency", "insert_after": "company",
             "description": "Gross pay plus employer pension and other employment costs, per month. Used by the Staff Recharge Run."},
        ],
    }
    create_custom_fields(fields, ignore_validate=True, update=True)
