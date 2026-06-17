# License: LGPL-3

from urllib.parse import unquote

from odoo import http
from odoo.http import request


class TwilioDialController(http.Controller):
    """Public TwiML endpoint for click-to-call.

    When the agent answers their phone, Twilio fetches this URL (via POST by
    default) to receive TwiML instructions that dial the contact.

    v19 note: methods includes both GET and POST — Twilio sends POST by default
    when it fetches the TwiML URL after the first leg (agent) answers.
    Accepting only GET causes Odoo to return 405 and the call drops silently.
    """

    @http.route(
        "/twilio/dial",
        type="http",
        auth="public",
        methods=["GET", "POST"],
        csrf=False,
        save_session=False,
    )
    def twilio_dial(self, to=None, **kwargs):
        to = to or kwargs.get("To") or ""
        to = unquote(to).strip()
        if not to:
            xml = (
                '<?xml version="1.0" encoding="UTF-8"?>'
                "<Response><Say>No number to dial.</Say><Hangup/></Response>"
            )
        else:
            xml = (
                '<?xml version="1.0" encoding="UTF-8"?>'
                "<Response><Dial>%s</Dial></Response>" % _escape_xml(to)
            )
        return request.make_response(
            xml, headers=[("Content-Type", "application/xml")]
        )


def _escape_xml(s):
    return (
        s.replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
        .replace("'", "&apos;")
    )
