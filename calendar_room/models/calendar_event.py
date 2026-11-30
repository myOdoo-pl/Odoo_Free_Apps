from datetime import datetime, time, timedelta

import pytz
from odoo import api, fields, models

# Context key set while one side (event or booking) updates the other one,
# so the update is not bounced back.
SKIP_SYNC = "calendar_room_skip_sync"

# Event fields that change the booking (room, time, visibility, owner).
SYNC_FIELDS = {
    "room_id",
    "name",
    "start",
    "stop",
    "duration",
    "allday",
    "start_date",
    "stop_date",
    "active",
    "privacy",
    "user_id",
    "event_tz",
}


class CalendarEvent(models.Model):
    _inherit = "calendar.event"

    room_id = fields.Many2one(
        "room.room",
        string="Room",
        index="btree_not_null",
        tracking=True,
        help="Meeting room booked for this event in the Meeting Rooms app.",
    )
    booking_id = fields.Many2one(
        "room.booking",
        string="Room Booking",
        copy=False,
        readonly=True,
        index="btree_not_null",
        ondelete="set null",
    )

    # ------------------------------------------------------------------
    # Onchange
    # ------------------------------------------------------------------

    @api.onchange("room_id")
    def _onchange_room_id_set_location(self):
        """Fill the location with the room name (invitations show it),
        unless the user typed a different location."""
        previous_room = self._origin.room_id
        if self.room_id and (
            not self.location or (previous_room and self.location == previous_room.name)
        ):
            self.location = self.room_id.name

    # ------------------------------------------------------------------
    # CRUD
    # ------------------------------------------------------------------

    @api.model_create_multi
    def create(self, vals_list):
        events = super().create(vals_list)
        if not self.env.context.get(SKIP_SYNC):
            events.filtered("room_id")._sync_room_booking()
        return events

    def write(self, vals):
        res = super().write(vals)
        if not self.env.context.get(SKIP_SYNC) and SYNC_FIELDS & vals.keys():
            # A recurrence update may have deleted some of the records.
            self.exists()._sync_room_booking()
        return res

    def unlink(self):
        bookings = self.booking_id
        res = super().unlink()
        bookings.exists().with_context(**{SKIP_SYNC: True}).unlink()
        return res

    # ------------------------------------------------------------------
    # Booking synchronisation
    # ------------------------------------------------------------------

    def _room_booking_tz(self):
        self.ensure_one()
        return pytz.timezone(self.event_tz or self.user_id.tz or self.env.user.tz or "UTC")

    def _room_booking_period(self):
        """Booked period in UTC (naive datetimes, as stored by Odoo).
        An all-day event books the room for whole days in the event timezone."""
        self.ensure_one()
        if not self.allday:
            return self.start, self.stop
        tz = self._room_booking_tz()
        start = tz.localize(datetime.combine(self.start_date, time.min))
        stop = tz.localize(datetime.combine(self.stop_date + timedelta(days=1), time.min))
        return (
            start.astimezone(pytz.utc).replace(tzinfo=None),
            stop.astimezone(pytz.utc).replace(tzinfo=None),
        )

    def _room_booking_name(self):
        """Bookings are visible to every internal user in the Meeting Rooms
        app, so a private event must not leak its title there."""
        self.ensure_one()
        # 19.0+ resolves the "default privacy" of the organizer.
        if "effective_privacy" in self._fields:
            privacy = self.effective_privacy
        else:
            privacy = self.privacy
        if privacy == "private":
            return self.env._("Private meeting")
        return self.name

    def _room_booking_vals(self):
        self.ensure_one()
        start, stop = self._room_booking_period()
        return {
            "name": self._room_booking_name(),
            "room_id": self.room_id.id,
            "start_datetime": start,
            "stop_datetime": stop,
            "organizer_id": self.user_id.id,
        }

    def _sync_room_booking(self):
        """Create, update or remove the booking so it matches the event."""
        for event in self.with_context(**{SKIP_SYNC: True}):
            booking = event.booking_id
            if event.room_id and event.active:
                vals = event._room_booking_vals()
                if booking:
                    # Writing the dates every time keeps the Meeting Rooms
                    # double-booking constraint active on a room change.
                    booking.write(vals)
                else:
                    event.booking_id = self.env["room.booking"].create(vals)
            elif booking:
                event.booking_id = False
                booking.unlink()

    def _room_event_vals_from_booking(self, booking):
        """Event values reflecting a booking changed in the Meeting Rooms app."""
        self.ensure_one()
        vals = {"room_id": booking.room_id.id}
        if self.allday:
            tz = self._room_booking_tz()
            start = pytz.utc.localize(booking.start_datetime).astimezone(tz)
            # The booking ends at midnight of the day after the last day.
            stop = pytz.utc.localize(booking.stop_datetime).astimezone(tz) - timedelta(seconds=1)
            vals.update(start_date=start.date(), stop_date=max(stop.date(), start.date()))
        else:
            vals.update(start=booking.start_datetime, stop=booking.stop_datetime)
        return vals
