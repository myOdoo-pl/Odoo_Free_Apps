====================
Calendar Room Booker
====================

Book a meeting room straight from a calendar event.

Odoo Enterprise ships the *Meeting Rooms* app, but a calendar event and a
room booking know nothing about each other. This module links them:

* pick a **Room** on a calendar event (form, quick create) and the room is
  booked in Meeting Rooms for the event time;
* changing the event time, duration, room, all-day flag or privacy updates
  the booking; archiving or deleting the event frees the room;
* recurrent events book every occurrence;
* moving or deleting the booking in Meeting Rooms (e.g. drag and drop in the
  Gantt view) updates the event;
* double booking is refused by the Meeting Rooms availability check;
* private events appear as "Private meeting" in Meeting Rooms.

Dependencies
============

* ``calendar`` (Community)
* ``room`` — Meeting Rooms (Enterprise)

Usage
=====

#. Install the module (Meeting Rooms must be available).
#. Create rooms in *Meeting Rooms > Configuration*.
#. In *Calendar*, create an event and select a **Room**.

Tests
=====

::

    odoo -d <db> -i calendar_room --test-enable --test-tags=/calendar_room --stop-after-init

Credits
=======

* myOdoo.pl — https://myodoo.pl — kontakt@myodoo.pl
