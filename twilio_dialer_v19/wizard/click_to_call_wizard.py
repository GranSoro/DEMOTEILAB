# License: LGPL-3

import re
from urllib.parse import quote

from odoo import api, fields, models

# E.164: starts with +, 7–15 digits total (no spaces or dashes)
_E164_RE = re.compile(r"^\+[1-9]\d{6,14}$")


def _normalize_e164(number):
    """Strip spaces, dashes and parentheses; return cleaned string."""
    if not number:
        return ""
    return re.sub(r"[\s\-\(\)]", "", number)


class ClickToCallWizard(models.TransientModel):
    _name = "twilio.click.to.call.wizard"
    _description = "Click-to-call via Twilio"

    from_number = fields.Selection(
        selection="_selection_from_number",
        string="From (Twilio number)",
        required=True,
    )
    to_number = fields.Char(
        "To (contact number)",
        help="Number to dial in E.164 format, e.g. +56912345678. "
             "Use the dialpad or type directly.",
    )
    caller_phone = fields.Char(
        "Your phone (rings first)",
        required=True,
        help="Your own phone in E.164 format, e.g. +56912345678. "
             "Twilio calls this number first; when you answer it connects you to the contact.",
    )

    # -------------------------------------------------------------------------
    # Dialpad helpers
    # -------------------------------------------------------------------------
    def _reopen_wizard(self):
        return {
            "type": "ir.actions.act_window",
            "res_model": self._name,
            "view_mode": "form",
            "target": "new",
            "res_id": self.id,
            "context": self.env.context,
        }

    def press_plus(self):
        self.ensure_one()
        if not (self.to_number or ""):
            self.to_number = "+"
        return self._reopen_wizard()

    def press_1(self):
        self.ensure_one()
        self.to_number = (self.to_number or "") + "1"
        return self._reopen_wizard()

    def press_2(self):
        self.ensure_one()
        self.to_number = (self.to_number or "") + "2"
        return self._reopen_wizard()

    def press_3(self):
        self.ensure_one()
        self.to_number = (self.to_number or "") + "3"
        return self._reopen_wizard()

    def press_4(self):
        self.ensure_one()
        self.to_number = (self.to_number or "") + "4"
        return self._reopen_wizard()

    def press_5(self):
        self.ensure_one()
        self.to_number = (self.to_number or "") + "5"
        return self._reopen_wizard()

    def press_6(self):
        self.ensure_one()
        self.to_number = (self.to_number or "") + "6"
        return self._reopen_wizard()

    def press_7(self):
        self.ensure_one()
        self.to_number = (self.to_number or "") + "7"
        return self._reopen_wizard()

    def press_8(self):
        self.ensure_one()
        self.to_number = (self.to_number or "") + "8"
        return self._reopen_wizard()

    def press_9(self):
        self.ensure_one()
        self.to_number = (self.to_number or "") + "9"
        return self._reopen_wizard()

    def press_0(self):
        self.ensure_one()
        self.to_number = (self.to_number or "") + "0"
        return self._reopen_wizard()

    def press_star(self):
        self.ensure_one()
        self.to_number = (self.to_number or "") + "*"
        return self._reopen_wizard()

    def press_hash(self):
        self.ensure_one()
        self.to_number = (self.to_number or "") + "#"
        return self._reopen_wizard()

    def press_backspace(self):
        self.ensure_one()
        self.to_number = (self.to_number or "")[:-1]
        return self._reopen_wizard()

    # -------------------------------------------------------------------------
    # Selection for Twilio numbers
    # -------------------------------------------------------------------------
    @api.model
    def _selection_from_number(self):
        config = self.env["twilio_config"].get_config()
        if not config:
            return []
        return [
            (n["phone_number"], n["friendly_name"] or n["phone_number"])
            for n in config.get_phone_numbers()
        ]

    # -------------------------------------------------------------------------
    # Call initiation
    # -------------------------------------------------------------------------
    def action_initiate_call(self):
        self.ensure_one()

        # 1. Config
        config = self.env["twilio_config"].get_config()
        if not config:
            return self._notify(
                "Configuration missing",
                "Go to Twilio → Configuration and enter your Account SID and Auth Token.",
                "warning",
            )

        # 2. Public base URL (Twilio must be able to reach this)
        base_url = (
            self.env["ir.config_parameter"]
            .sudo()
            .get_param("web.base.url", "")
            .rstrip("/")
        )
        if not base_url or any(x in base_url for x in ("localhost", "127.0.0.1", "0.0.0.0")):
            return self._notify(
                "Configuration error",
                "web.base.url must be a public HTTPS URL so Twilio can reach the TwiML "
                "webhook (current: '%s'). Update it in Settings → Technical → System Parameters."
                % base_url,
                "danger",
            )

        # 3. Validate to_number
        to_number = _normalize_e164(self.to_number or "")
        if not to_number:
            return self._notify(
                "Number required",
                "Enter the destination number before calling.",
                "warning",
            )

        # 4. Validate caller_phone (E.164 required by Twilio)
        caller_phone = _normalize_e164(self.caller_phone or "")
        if not caller_phone:
            return self._notify(
                "Your phone is required",
                "Enter the phone number that will ring first (your own number).",
                "warning",
            )
        if not _E164_RE.match(caller_phone):
            return self._notify(
                "Invalid phone format",
                "Your phone must be in E.164 format (e.g. +56912345678). "
                "Received: '%s'" % caller_phone,
                "danger",
            )

        # 5. Build TwiML callback URL and call Twilio
        twiml_url = base_url + "/twilio/dial?to=" + quote(to_number)
        try:
            config._twilio_request(
                "/2010-04-01/Accounts/%s/Calls.json" % config.account_sid,
                method="POST",
                data={
                    "To": caller_phone,       # agent's phone rings first
                    "From": self.from_number, # Twilio DID number
                    "Url": twiml_url,         # TwiML with the contact's number
                },
            )
            return self._notify(
                "Call initiated",
                "Your phone will ring shortly. Answer to connect to %s." % to_number,
                "success",
            )
        except ValueError as exc:
            return self._notify("Call failed", str(exc), "danger")

    # -------------------------------------------------------------------------
    # Notification helper
    # -------------------------------------------------------------------------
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
