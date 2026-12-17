app_name = "group_erp"
app_title = "Group ERP"
app_publisher = "TekSphere Group"
app_description = "Group ERP customizations for ERPNext"
app_email = "it@example.com"
app_license = "mit"

required_apps = ["erpnext", "hrms"]

# Loaded once in the desk; wires the Executing Entity field to Project on transaction forms
app_include_js = "group_erp.bundle.js"

after_install = "group_erp.install.after_install"
after_migrate = "group_erp.install.after_migrate"

# Documents that can be issued in a partner's name (Executing Entity)
_partner_docs = [
    "Quotation",
    "Sales Order",
    "Delivery Note",
    "Sales Invoice",
    "Purchase Order",
    "Purchase Invoice",
    "Journal Entry",
    "Payment Entry",
]

doc_events = {
    dt: {
        "before_insert": "group_erp.partners.fill_from_project",
        "before_naming": "group_erp.partners.set_partner_naming_series",
        "validate": "group_erp.partners.validate_executing_entity",
    }
    for dt in _partner_docs
}

# Partner invoices post to the partner accounts (set on each Company)
for _dt in ("Sales Invoice", "Purchase Invoice"):
    doc_events[_dt]["before_validate"] = "group_erp.partners.apply_partner_accounts"

scheduler_events = {
    "daily": ["group_erp.real_estate.daily", "group_erp.coworking.daily"],
}
