{
    "name": "Calendar Room Booker",
    "summary": "Book a meeting room straight from a calendar event.",
    "description": """
Select a meeting room on a calendar event and the module books it in the
Meeting Rooms app. The booking follows the event: time, room, archiving,
deletion and recurrences. Changes made to the booking in the Meeting Rooms
app (e.g. drag and drop in the Gantt view) are applied back to the event.
""",
    "author": "myOdoo.pl",
    "website": "https://myodoo.pl",
    "category": "Productivity/Calendar",
    "version": "18.0.1.0.0",
    "license": "LGPL-3",
    "depends": [
        "calendar",
        "room",
    ],
    "data": [
        "views/calendar_views.xml",
        "views/room_booking_views.xml",
    ],
    "images": ["static/description/banner.png"],
    "installable": True,
    "auto_install": False,
}
