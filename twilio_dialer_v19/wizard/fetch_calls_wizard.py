# License: LGPL-3

from odoo import fields, models

# Reuse the date parser from send_sms_wizard
from .send_sms_wizard import _parse_twilio_date


class TwilioCallLine(models.TransientModel):
    _name = "twilio.call.line"
    _description = "Twilio call log (fetched)"
    _order = "date_created desc"

    from_number = fields.Char("From")
    to_number = fields.Char("To")
    direction = fields.Char("Direction")
    status = fields.Char("Status")
    duration = fields.Integer("Duration (s)", default=0)
    date_created = fields.Datetime("Date")
    sid = fields.Char("SID")
    recording_url = fields.Char("Recording URL", readonly=True)


class FetchCallsWizard(models.TransientModel):
    _name = "twilio.fetch.calls.wizard"
    _description = "Fetch Call Logs from Twilio"

    def action_fetch(self):
        config = self.env["twilio_config"].get_config()
        if not config or not config.account_sid or not config.auth_token:
            return {
                "type": "ir.actions.client",
                "tag": "display_notification",
                "params": {
                    "title": "Configuration missing",
                    "message": "Set Twilio Account SID and Auth Token in Twilio → Configuration.",
                    "type": "warning",
                    "sticky": True,
                },
            }

        line_model = self.env["twilio.call.line"]
        line_model.search([]).unlink()
        try:
            path = "/2010-04-01/Accounts/%s/Calls.json?PageSize=50" % config.account_sid
            while path:
                data = config._twilio_request(path)
                for c in data.get("calls", []):
                    rec_url = self._fetch_recording_url(config, c)
                    line_model.create({
                        "from_number": c.get("from"),
                        "to_number": c.get("to"),
                        "direction": c.get("direction"),
                        "status": c.get("status"),
                        "duration": int(c.get("duration") or 0),
                        # v19 fix: parse RFC 2822 → Odoo Datetime string
                        "date_created": _parse_twilio_date(c.get("date_created")),
                        "sid": c.get("sid"),
                        "recording_url": rec_url,
                    })
                path = data.get("next_page_uri")
            return {
                "type": "ir.actions.act_window",
                "name": "Call Logs",
                "res_model": "twilio.call.line",
                # v19: use 'list' instead of deprecated 'tree'
                "view_mode": "list",
                "target": "current",
                "context": {"create": False, "delete": False},
            }
        except Exception as exc:
            return {
                "type": "ir.actions.client",
                "tag": "display_notification",
                "params": {
                    "title": "Fetch failed",
                    "message": str(exc),
                    "type": "danger",
                    "sticky": True,
                },
            }

    def _fetch_recording_url(self, config, call):
        """Try to fetch the recording URL for a call; returns None on failure."""
        call_sid = call.get("sid")
        try:
            rec_data = config._twilio_request(
                "/2010-04-01/Accounts/%s/Recordings.json?CallSid=%s"
                % (config.account_sid, call_sid)
            )
            recordings = rec_data.get("recordings", [])
            if recordings:
                uri = recordings[0].get("uri", "")
                return "https://api.twilio.com" + uri.replace(".json", ".mp3")
        except Exception:
            pass
        return None
