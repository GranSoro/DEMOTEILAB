# License: LGPL-3

from email.utils import parsedate_to_datetime

from odoo import api, fields, models


def _parse_twilio_date(raw):
    """Convert Twilio's RFC 2822 date string to a naive UTC datetime string
    that Odoo's Datetime field accepts ('YYYY-MM-DD HH:MM:SS').

    Twilio returns dates like: 'Mon, 15 Jan 2024 12:00:00 +0000'
    Odoo Datetime fields expect: '2024-01-15 12:00:00'
    """
    if not raw:
        return False
    try:
        dt = parsedate_to_datetime(raw)
        # Convert to UTC and strip timezone info for Odoo storage
        import datetime
        utc = dt.utctimetuple()
        return "%04d-%02d-%02d %02d:%02d:%02d" % utc[:6]
    except Exception:
        return False


class TwilioSmsLine(models.TransientModel):
    _name = "twilio.sms.line"
    _description = "Twilio SMS message (fetched)"
    _order = "date_created desc"

    from_number = fields.Char("From")
    to_number = fields.Char("To")
    body = fields.Text("Body")
    date_created = fields.Datetime("Date")
    status = fields.Char("Status")
    sid = fields.Char("SID")


class SendSmsWizard(models.TransientModel):
    _name = "twilio.send.sms.wizard"
    _description = "Send SMS via Twilio"

    from_number = fields.Selection(
        selection="_selection_from_number",
        string="From",
        required=True,
    )
    to_number = fields.Char(
        "To",
        required=True,
        help="Destination phone in E.164 format, e.g. +56912345678",
    )
    body = fields.Text("Message", required=True)

    @api.model
    def _selection_from_number(self):
        config = self.env["twilio_config"].get_config()
        if not config:
            return []
        return [
            (n["phone_number"], n["friendly_name"] or n["phone_number"])
            for n in config.get_phone_numbers()
        ]

    def action_send_sms(self):
        self.ensure_one()
        config = self.env["twilio_config"].get_config()
        if not config:
            return self._notify(
                "Configuration missing",
                "Go to Twilio → Configuration and enter your credentials.",
                "warning",
            )
        try:
            config._twilio_request(
                "/2010-04-01/Accounts/%s/Messages.json" % config.account_sid,
                method="POST",
                data={
                    "From": self.from_number,
                    "To": self.to_number,
                    "Body": self.body,
                },
            )
            return self._notify("SMS sent", "Message sent to %s." % self.to_number, "success")
        except ValueError as exc:
            return self._notify("Failed to send SMS", str(exc), "danger")

    def _notify(self, title, message, msg_type):
        return {
            "type": "ir.actions.client",
            "tag": "display_notification",
            "params": {
                "title": title,
                "message": message,
                "type": msg_type,
                "sticky": msg_type in ("danger", "warning"),
            },
        }


class FetchSmsWizard(models.TransientModel):
    _name = "twilio.fetch.sms.wizard"
    _description = "Fetch SMS History from Twilio"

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

        line_model = self.env["twilio.sms.line"]
        line_model.search([]).unlink()
        try:
            path = "/2010-04-01/Accounts/%s/Messages.json?PageSize=50" % config.account_sid
            while path:
                data = config._twilio_request(path)
                for m in data.get("messages", []):
                    line_model.create({
                        "from_number": m.get("from"),
                        "to_number": m.get("to"),
                        "body": m.get("body"),
                        # v19 fix: parse RFC 2822 → Odoo Datetime string
                        "date_created": _parse_twilio_date(m.get("date_created")),
                        "status": m.get("status"),
                        "sid": m.get("sid"),
                    })
                path = data.get("next_page_uri")
            return {
                "type": "ir.actions.act_window",
                "name": "SMS History",
                "res_model": "twilio.sms.line",
                # v19: use 'list' instead of deprecated 'tree'
                "view_mode": "list",
                "target": "current",
                "context": {"create": False, "delete": False},
            }
        except ValueError as exc:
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
