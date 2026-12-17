import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import flt, get_datetime, time_diff_in_hours

from group_erp.coworking import hours_remaining


class MeetingRoomBooking(Document):
    def validate(self):
        room = frappe.db.get_value("Office Space", self.meeting_room, ["space_type", "status"], as_dict=True)
        if room.space_type != "Meeting Room":
            frappe.throw(_("{0} is not a meeting room.").format(self.meeting_room))
        if room.status == "Out of Service":
            frappe.throw(_("{0} is out of service.").format(self.meeting_room))
        if get_datetime(self.to_time) <= get_datetime(self.from_time):
            frappe.throw(_("'To' must be after 'From'."))

        if self.membership:
            m = frappe.db.get_value("Coworking Membership", self.membership,
                                    ["member", "status", "docstatus"], as_dict=True)
            if m.docstatus != 1 or m.status != "Active":
                frappe.throw(_("Membership {0} is not active.").format(self.membership))
            self.member = m.member
        elif not (self.member or self.guest_name):
            frappe.throw(_("Enter the member or the walk-in guest's name."))

        self.hours = flt(time_diff_in_hours(self.to_time, self.from_time), 2)
        if self.status == "Booked":
            self.check_clash()
            self.split_hours()
        else:
            self.included_hours_used = 0
            self.billable_hours = 0
        self.charge_amount = flt(flt(self.billable_hours) * flt(self.hourly_rate), 2)

    def check_clash(self):
        clash = frappe.db.sql(
            """select name, from_time, to_time from `tabMeeting Room Booking`
            where meeting_room = %s and status = 'Booked' and name != %s
                and from_time < %s and to_time > %s limit 1""",
            (self.meeting_room, self.name or "", self.to_time, self.from_time),
            as_dict=True,
        )
        if clash:
            c = clash[0]
            frappe.throw(_("{0} is already booked from {1} to {2} ({3}).").format(
                self.meeting_room, frappe.format(c.from_time, "Datetime"), frappe.format(c.to_time, "Datetime"), c.name))

    def split_hours(self):
        if not self.membership:
            self.included_hours_used = 0
            self.billable_hours = self.hours
            return
        remaining = hours_remaining(self.membership, exclude_booking=None if self.is_new() else self.name)
        self.included_hours_used = min(self.hours, remaining)
        self.billable_hours = flt(self.hours - self.included_hours_used, 2)

    def on_update(self):
        if self.membership:
            update_hours_used(self.membership)
        self.sync_charge()

    def on_trash(self):
        if self.coworking_charge:
            if frappe.db.get_value("Coworking Charge", self.coworking_charge, "sales_invoice"):
                frappe.throw(_("This booking has already been invoiced; cancel it instead of deleting."))
            frappe.db.set_value("Meeting Room Booking", self.name, "coworking_charge", None)
            frappe.delete_doc("Coworking Charge", self.coworking_charge, ignore_permissions=True)

    def after_delete(self):
        if self.membership:
            update_hours_used(self.membership)

    def sync_charge(self):
        """Members: extra hours become a Coworking Charge on their next invoice."""
        if not self.membership:
            return
        charge = self.coworking_charge
        billed = charge and frappe.db.get_value("Coworking Charge", charge, "sales_invoice")
        if billed:
            return
        if flt(self.charge_amount) > 0:
            item = meeting_room_item()
            values = {
                "membership": self.membership, "date": frappe.utils.getdate(self.from_time),
                "item": item, "qty": self.billable_hours, "rate": self.hourly_rate,
                "amount": self.charge_amount, "meeting_room_booking": self.name,
                "description": _("Meeting room {0}, {1} (extra hours)").format(
                    frappe.db.get_value("Office Space", self.meeting_room, "space_name"),
                    frappe.format(self.from_time, "Datetime")),
            }
            if charge:
                frappe.get_doc("Coworking Charge", charge).update(values).save(ignore_permissions=True)
            else:
                doc = frappe.get_doc(dict(values, doctype="Coworking Charge")).insert(ignore_permissions=True)
                self.db_set("coworking_charge", doc.name)
        elif charge:
            self.db_set("coworking_charge", None)
            frappe.delete_doc("Coworking Charge", charge, ignore_permissions=True)


def update_hours_used(membership):
    period_start = frappe.db.get_value("Coworking Membership", membership, "period_start")
    filters = {"membership": membership, "status": "Booked"}
    if period_start:
        filters["from_time"] = [">=", period_start]
    used = sum(flt(r.included_hours_used) for r in frappe.get_all(
        "Meeting Room Booking", filters=filters, fields=["included_hours_used"]))
    frappe.db.set_value("Coworking Membership", membership, "meeting_hours_used", used)


def meeting_room_item():
    item = frappe.db.get_single_value("Selling Settings", "meeting_room_item") if frappe.get_meta(
        "Selling Settings").has_field("meeting_room_item") else None
    item = item or ("Meeting Room Hire" if frappe.db.exists("Item", "Meeting Room Hire") else None)
    if not item:
        frappe.throw(_("Create a non-stock service Item named 'Meeting Room Hire' to charge extra meeting room hours."))
    return item
