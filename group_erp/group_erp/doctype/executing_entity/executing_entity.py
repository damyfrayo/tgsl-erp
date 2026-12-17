import re

import frappe
from frappe import _
from frappe.custom.doctype.property_setter.property_setter import make_property_setter
from frappe.model.document import Document

from group_erp.partners import SERIES_CODES, series_for


class ExecutingEntity(Document):
    def validate(self):
        self.code = (self.code or "").strip().upper()
        if not re.fullmatch(r"[A-Z0-9]{2,6}", self.code):
            frappe.throw(_("Code must be 2 to 6 capital letters or digits, for example ABC."))

    def on_update(self):
        add_partner_series(self.code)


def add_partner_series(code):
    """List the partner's numbering in each document's Series options."""
    for doctype in SERIES_CODES:
        meta = frappe.get_meta(doctype)
        field = meta.get_field("naming_series")
        if not field:
            continue
        options = [o for o in (field.options or "").split("\n") if o.strip()]
        series = series_for(code, doctype)
        if series in options:
            continue
        options.append(series)
        make_property_setter(
            doctype, "naming_series", "options", "\n".join(options), "Text",
            validate_fields_for_doctype=False,
        )
