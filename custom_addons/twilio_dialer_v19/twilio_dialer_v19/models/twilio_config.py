# License: LGPL-3

import base64
import json
import urllib.error
import urllib.request
from urllib.parse import urlencode

from odoo import api, fields, models


class TwilioConfig(models.Model):
    _name = "twilio_config"
    _description = "Twilio Configuration"
    _rec_name = "account_sid"

    company_id = fields.Many2one(
        "res.company",
        required=True,
        default=lambda self: self.env.company,
    )
    account_sid = fields.Char(
        "Account SID",
        required=True,
        help="Twilio Account SID (starts with AC…)",
    )
    auth_token = fields.Char(
        "Auth Token",
        required=True,
        help="Twilio Auth Token — keep this secret.",
    )
    default_from_number = fields.Char(
        "Default From Number",
        help="Default Twilio phone number for outbound calls and SMS (E.164, e.g. +56212345678).",
    )

    # -------------------------------------------------------------------------
    # Twilio REST helper
    # -------------------------------------------------------------------------
    def _twilio_request(self, path, method="GET", data=None):
        """Perform an authenticated request to the Twilio REST API.

        :param path: API path, e.g. '/2010-04-01/Accounts/ACxxx/Calls.json'
        :param method: HTTP method ('GET' or 'POST')
        :param data: dict of POST fields (ignored for GET)
        :returns: parsed JSON response as dict
        :raises ValueError: with a human-readable message on HTTP / network errors
        """
        self.ensure_one()
        url = "https://api.twilio.com" + path
        credentials = base64.b64encode(
            (self.account_sid + ":" + self.auth_token).encode()
        ).decode()
        headers = {"Authorization": "Basic " + credentials}
        body = None
        if method == "POST" and data:
            headers["Content-Type"] = "application/x-www-form-urlencoded"
            body = urlencode(data).encode()

        req = urllib.request.Request(url, data=body, headers=headers, method=method)
        try:
            with urllib.request.urlopen(req, timeout=30) as resp:
                return json.loads(resp.read().decode())
        except urllib.error.HTTPError as exc:
            # Try to surface Twilio's human-readable error message
            raw = b""
            try:
                raw = exc.read()
                payload = json.loads(raw.decode())
                msg = payload.get("message") or payload.get("detail") or str(exc)
            except Exception:
                msg = raw.decode(errors="replace") or str(exc)
            raise ValueError("Twilio API error %s: %s" % (exc.code, msg)) from exc
        except urllib.error.URLError as exc:
            raise ValueError("Network error: %s" % exc.reason) from exc

    # -------------------------------------------------------------------------
    # Actions
    # -------------------------------------------------------------------------
    def action_test_connection(self):
        """Verify credentials by fetching account info from Twilio."""
        self.ensure_one()
        try:
            self._twilio_request("/2010-04-01/Accounts/%s.json" % self.account_sid)
            return {
                "type": "ir.actions.client",
                "tag": "display_notification",
                "params": {
                    "title": "Connection successful",
                    "message": "Twilio credentials are valid.",
                    "type": "success",
                    "sticky": False,
                },
            }
        except ValueError as exc:
            return {
                "type": "ir.actions.client",
                "tag": "display_notification",
                "params": {
                    "title": "Connection failed",
                    "message": str(exc),
                    "type": "danger",
                    "sticky": True,
                },
            }

    # -------------------------------------------------------------------------
    # Helpers used by wizards
    # -------------------------------------------------------------------------
    def get_phone_numbers(self):
        """Return a list of IncomingPhoneNumbers from Twilio."""
        self.ensure_one()
        if not self.account_sid or not self.auth_token:
            return []
        try:
            data = self._twilio_request(
                "/2010-04-01/Accounts/%s/IncomingPhoneNumbers.json?PageSize=100"
                % self.account_sid
            )
            return [
                {
                    "sid": r["sid"],
                    "phone_number": r.get("phone_number", ""),
                    "friendly_name": r.get("friendly_name") or r.get("phone_number", ""),
                }
                for r in data.get("incoming_phone_numbers", [])
            ]
        except ValueError:
            return []

    @api.model
    def get_config(self):
        """Return the Twilio config for the current company, or empty recordset."""
        return self.search([("company_id", "=", self.env.company.id)], limit=1)
