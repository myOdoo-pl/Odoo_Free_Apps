"""Clean up bookings left by version 17.0.1.0.0.

1.0.0 hid the booking of an archived event through a related ``active`` field
(removed in 2.0.0). After the upgrade such bookings would show up again and
block the room, so they are deleted. Bookings of private events get the
neutral name. Booking times are not touched: re-computing them could clash
with other bookings and stop the upgrade.
"""

from odoo import SUPERUSER_ID, _, api
from odoo.addons.calendar_room.models.calendar_event import SKIP_SYNC


def migrate(cr, version):
    if not version:
        return
    env = api.Environment(cr, SUPERUSER_ID, {SKIP_SYNC: True})
    events = (
        env["calendar.event"].with_context(active_test=False).search([("booking_id", "!=", False)])
    )

    archived = events.filtered(lambda event: not event.active)
    bookings = archived.booking_id
    archived.booking_id = False
    bookings.unlink()

    private = (events - archived).filtered(lambda event: event.privacy == "private")
    private.booking_id.name = _("Private meeting")
