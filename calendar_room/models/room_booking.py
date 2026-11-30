from odoo import api, fields, models

from .calendar_event import SKIP_SYNC

# Booking fields that move the linked event.
EVENT_SYNC_FIELDS = {"room_id", "start_datetime", "stop_datetime"}


class RoomBooking(models.Model):
    _inherit = "room.booking"

    calendar_event_ids = fields.One2many(
        "calendar.event", "booking_id", string="Calendar Events", readonly=True
    )
    calendar_event_id = fields.Many2one(
        "calendar.event", string="Calendar Event", compute="_compute_calendar_event_id"
    )

    @api.depends("calendar_event_ids")
    def _compute_calendar_event_id(self):
        for booking in self:
            booking.calendar_event_id = booking.calendar_event_ids[:1]

    def write(self, vals):
        res = super().write(vals)
        if not self.env.context.get(SKIP_SYNC) and EVENT_SYNC_FIELDS & vals.keys():
            # Booking moved in the Meeting Rooms app (e.g. Gantt drag and
            # drop): move the event, then normalise the booking from it.
            for booking in self:
                for event in booking.calendar_event_ids:
                    event.with_context(**{SKIP_SYNC: True}).write(
                        event._room_event_vals_from_booking(booking)
                    )
                    event._sync_room_booking()
        return res

    def unlink(self):
        events = self.calendar_event_ids
        res = super().unlink()
        if not self.env.context.get(SKIP_SYNC):
            # Booking cancelled in the Meeting Rooms app: the event no longer
            # has a room (the change is tracked in the event chatter).
            events.exists().with_context(**{SKIP_SYNC: True}).write({"room_id": False})
        return res
