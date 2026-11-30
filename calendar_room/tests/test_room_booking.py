from datetime import datetime, timedelta

from odoo.tests import tagged

from .common import CalendarRoomCommon


@tagged("post_install", "-at_install", "calendar_room")
class TestRoomBooking(CalendarRoomCommon):
    def test_booking_moved_in_rooms_app_moves_event(self):
        """Move the event when its booking is moved in the Meeting Rooms app."""
        event = self._create_event()
        new_start = self.start + timedelta(hours=4)
        event.booking_id.write(
            {"start_datetime": new_start, "stop_datetime": new_start + timedelta(hours=2)}
        )
        self.assertEqual(event.start, new_start)
        self.assertEqual(event.stop, new_start + timedelta(hours=2))

    def test_booking_room_change_changes_event_room(self):
        """Change the event room when the booking is moved to another room."""
        event = self._create_event()
        event.booking_id.room_id = self.room_b
        self.assertEqual(event.room_id, self.room_b)

    def test_booking_cancelled_clears_event_room(self):
        """Keep the event but clear its room when the booking is deleted."""
        event = self._create_event()
        event.booking_id.unlink()
        self.assertTrue(event.exists())
        self.assertFalse(event.room_id)
        self.assertFalse(event.booking_id)

    def test_allday_booking_move_keeps_whole_days(self):
        """Move an all-day event by date and keep its booking on whole days."""
        event = self._create_event(
            allday=True,
            start=datetime(2030, 3, 4, 8, 0),
            stop=datetime(2030, 3, 4, 18, 0),
        )
        event.booking_id.write(
            {
                "start_datetime": datetime(2030, 3, 6, 10, 0),
                "stop_datetime": datetime(2030, 3, 6, 12, 0),
            }
        )
        self.assertEqual(event.start_date, datetime(2030, 3, 6).date())
        self.assertEqual(event.stop_date, datetime(2030, 3, 6).date())
        self.assertEqual(event.booking_id.start_datetime, datetime(2030, 3, 6, 0, 0))
        self.assertEqual(event.booking_id.stop_datetime, datetime(2030, 3, 7, 0, 0))

    def test_booking_without_event_is_untouched(self):
        """Leave bookings made directly in the Meeting Rooms app alone."""
        booking = self.env["room.booking"].create(
            {
                "name": "Walk-in",
                "room_id": self.room_a.id,
                "start_datetime": self.start,
                "stop_datetime": self.stop,
            }
        )
        booking.stop_datetime = self.stop + timedelta(hours=1)
        self.assertFalse(booking.calendar_event_id)
        booking.unlink()
