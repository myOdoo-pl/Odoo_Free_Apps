v2.0.0 (17.0) / v1.0.0 (18.0, 19.0, 20.0)
=========================================
* Upgrade from 17.0.1.0.0: bookings of archived events (hidden by the
  removed ``active`` field) are deleted, bookings of private events are
  renamed; booking times are left as they were.
* Rewritten synchronisation, the same code in 17.0-20.0:

  * a room change moves the existing booking (no delete and re-create),
    the double-booking check of Meeting Rooms still applies;
  * duration, all-day, privacy and organizer changes update the booking;
  * all-day events book whole days in the organizer timezone;
  * archiving an event frees the room, restoring it books the room again;
  * recurrences: every occurrence is booked, "all events" / "following
    events" updates and mass deletion keep the bookings consistent;
  * a booking moved or deleted in the Meeting Rooms app updates the event;
  * private events show "Private meeting" instead of their title in the
    Meeting Rooms app;
  * the room fills an empty event location (shown in invitations).

* Removed the ``active`` related field on ``room.booking`` (it was based on a
  One2many and could not work reliably).
* Room shown in the event form, quick create, calendar popover, list view,
  search (filter and group by) and the booking form links to its event.
* Added ``license`` key, translation template and automated tests.

v1.0.0 (17.0)
=============
* Added fields room_id/booking_id on calendar.event model.
* Added fields event_id/active on room.booking model.
* Overwritten create/write/unlink method on calendar.event to create room.booking and edit it accordingly.
* Added room_id field on calendar.event views.
