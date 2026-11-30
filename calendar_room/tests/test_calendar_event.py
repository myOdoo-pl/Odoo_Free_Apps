from datetime import datetime, timedelta

from odoo.exceptions import ValidationError
from odoo.tests import tagged

from .common import CalendarRoomCommon


@tagged("post_install", "-at_install", "calendar_room")
class TestCalendarEvent(CalendarRoomCommon):
    def test_create_with_room_books_room(self):
        """Book the room for the event time when an event with a room is created."""
        event = self._create_event()
        booking = event.booking_id
        self.assertTrue(booking)
        self.assertEqual(booking.room_id, self.room_a)
        self.assertEqual(booking.name, "Board meeting")
        self.assertEqual(booking.start_datetime, self.start)
        self.assertEqual(booking.stop_datetime, self.stop)
        self.assertEqual(booking.organizer_id, event.user_id)
        self.assertEqual(booking.calendar_event_id, event)

    def test_create_without_room_books_nothing(self):
        """Create no booking for an event without a room."""
        event = self._create_event(room_id=False)
        self.assertFalse(event.booking_id)
        self.assertFalse(self._bookings())

    def test_time_change_moves_booking(self):
        """Move the booking when the event start, stop or duration changes."""
        event = self._create_event()
        new_start = self.start + timedelta(hours=2)
        event.write({"start": new_start, "stop": new_start + timedelta(hours=1)})
        self.assertEqual(event.booking_id.start_datetime, new_start)
        self.assertEqual(event.booking_id.stop_datetime, new_start + timedelta(hours=1))

        event.duration = 3
        self.assertEqual(event.booking_id.stop_datetime, new_start + timedelta(hours=3))

    def test_room_change_keeps_booking_record(self):
        """Move the same booking to the new room when the event room changes."""
        event = self._create_event()
        booking = event.booking_id
        event.room_id = self.room_b
        self.assertEqual(event.booking_id, booking)
        self.assertEqual(booking.room_id, self.room_b)
        self.assertFalse(self._bookings(self.room_a))

    def test_room_change_to_busy_room_is_refused(self):
        """Refuse moving an event to a room already booked at that time."""
        self._create_event(room_id=self.room_b.id, name="Other meeting")
        event = self._create_event()
        with self.assertRaises(ValidationError):
            event.room_id = self.room_b

    def test_clear_room_removes_booking(self):
        """Remove the booking when the room is cleared on the event."""
        event = self._create_event()
        booking = event.booking_id
        event.room_id = False
        self.assertFalse(event.booking_id)
        self.assertFalse(booking.exists())

    def test_archive_frees_room_and_restore_books_again(self):
        """Free the room when the event is archived and book it again on restore."""
        event = self._create_event()
        booking = event.booking_id
        event.action_archive()
        self.assertFalse(booking.exists())
        self.assertEqual(event.room_id, self.room_a, "the event keeps its room")

        event.action_unarchive()
        self.assertTrue(event.booking_id)
        self.assertEqual(event.booking_id.start_datetime, self.start)

    def test_unlink_removes_booking(self):
        """Remove the booking when the event is deleted."""
        event = self._create_event()
        booking = event.booking_id
        event.unlink()
        self.assertFalse(booking.exists())

    def test_double_booking_is_refused(self):
        """Refuse a second overlapping event in the same room, allow another room."""
        self._create_event()
        with self.assertRaises(ValidationError):
            self._create_event(name="Clashing meeting")
        other = self._create_event(name="Other room", room_id=self.room_b.id)
        self.assertEqual(other.booking_id.room_id, self.room_b)

    def test_private_event_hides_title_in_booking(self):
        """Hide the title of a private event in its booking."""
        event = self._create_event(privacy="private", name="Salary review")
        self.assertEqual(event.booking_id.name, "Private meeting")
        event.privacy = "public"
        self.assertEqual(event.booking_id.name, "Salary review")

    def test_allday_event_books_whole_days_in_organizer_timezone(self):
        """Book whole days in the organizer timezone for an all-day event."""
        self.env.user.tz = "Europe/Warsaw"
        event = self._create_event(
            allday=True,
            start=datetime(2030, 3, 4, 8, 0),
            stop=datetime(2030, 3, 5, 18, 0),
        )
        # Warsaw is UTC+1 in March 2030: 4 March 00:00 local = 3 March 23:00 UTC.
        self.assertEqual(event.booking_id.start_datetime, datetime(2030, 3, 3, 23, 0))
        self.assertEqual(event.booking_id.stop_datetime, datetime(2030, 3, 5, 23, 0))

    def test_recurrence_books_every_occurrence(self):
        """Book the room for every occurrence of a recurrent event."""
        event = self._create_recurrent_event(count=3)
        events = event.recurrence_id.calendar_event_ids
        self.assertEqual(len(events), 3)
        bookings = self._bookings()
        self.assertEqual(len(bookings), 3)
        self.assertEqual(bookings.calendar_event_ids, events)

    def test_recurrence_time_shift_for_all_events(self):
        """Move all bookings when all occurrences are shifted by less than their length."""
        event = self._create_recurrent_event(count=3)
        new_start = self.start + timedelta(minutes=30)
        event.write(
            {
                "recurrence_update": "all_events",
                "start": new_start,
                "stop": new_start + timedelta(hours=1),
            }
        )
        bookings = self._bookings()
        self.assertEqual(len(bookings), 3)
        self.assertEqual(
            bookings.mapped("start_datetime"),
            [new_start + timedelta(days=day) for day in range(3)],
        )
        active_events = self.env["calendar.event"].search([("room_id", "=", self.room_a.id)])
        self.assertEqual(bookings.calendar_event_ids, active_events)

    def test_recurrence_delete_all_events_removes_bookings(self):
        """Remove every booking when the whole recurrence is deleted."""
        event = self._create_recurrent_event(count=3)
        event.action_mass_deletion("all_events")
        self.assertFalse(self._bookings())

    def test_room_fills_empty_location(self):
        """Fill an empty location with the room name, keep a typed one."""
        event = self.env["calendar.event"].new({"name": "Draft", "room_id": self.room_a.id})
        event._onchange_room_id_set_location()
        self.assertEqual(event.location, "Room A")

        event = self.env["calendar.event"].new(
            {"name": "Draft", "room_id": self.room_a.id, "location": "Client office"}
        )
        event._onchange_room_id_set_location()
        self.assertEqual(event.location, "Client office")
