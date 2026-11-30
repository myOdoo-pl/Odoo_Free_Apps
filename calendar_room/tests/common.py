from datetime import datetime

from odoo.tests.common import TransactionCase


class CalendarRoomCommon(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.office = cls.env["room.office"].create({"name": "Test Office"})
        cls.room_a, cls.room_b = cls.env["room.room"].create(
            [
                {"name": "Room A", "office_id": cls.office.id},
                {"name": "Room B", "office_id": cls.office.id},
            ]
        )
        # All-day bookings use the organizer timezone: make it explicit.
        cls.env.user.tz = "UTC"
        cls.start = datetime(2030, 3, 4, 9, 0)
        cls.stop = datetime(2030, 3, 4, 10, 0)

    def _create_event(self, **values):
        """Create a one-hour event on 2030-03-04 09:00 UTC in Room A,
        organised by the current user.

        Keyword arguments override the defaults (e.g. ``room_id=False``).
        """
        vals = {
            "name": "Board meeting",
            "start": self.start,
            "stop": self.stop,
            "room_id": self.room_a.id,
        }
        vals.update(values)
        return self.env["calendar.event"].create(vals)

    def _create_recurrent_event(self, count=3, **values):
        """Create a daily recurrence of ``count`` one-hour events in Room A,
        starting 2030-03-04 09:00 UTC."""
        return self._create_event(
            recurrency=True,
            rrule_type="daily",
            interval=1,
            end_type="count",
            count=count,
            event_tz="UTC",
            **values,
        )

    def _bookings(self, room=None):
        """Bookings of the given room (Room A by default), oldest first."""
        room = room or self.room_a
        return self.env["room.booking"].search([("room_id", "=", room.id)], order="start_datetime")
