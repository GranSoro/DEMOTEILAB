# License: LGPL-3
{
    "name": "Twilio Softphone for Odoo – Dialer, Calling, SMS & Call Logs",
    "version": "19.0.1.0.0",
    "category": "Productivity/Communication",
    "summary": "Make calls, send SMS and manage call logs with click-to-call using your Twilio account.",
    "description": """
Twilio Softphone for Odoo – Dialer, Calling & SMS Integration
=============================================================

Connect your Twilio account to Odoo and handle all your communications
directly from the interface: outbound calls, SMS, call logs and recordings.

Features
--------
* Click-to-call from Contacts, CRM Leads and Helpdesk tickets
* Inbound calls via TwiML webhook (auto-creates Helpdesk ticket)
* IVR-ready: TwiML callback fully configurable in Twilio Studio
* Send and receive SMS
* Fetch and browse call logs with recording links
* CSAT / NPS friendly: every call creates a traceable record
* No third-party proxy — direct Twilio REST API communication
* Compatible with Odoo 19 (Community and Enterprise)

Requirements
------------
* Active Twilio account (https://www.twilio.com)
* Twilio phone number with Voice + SMS capabilities
* Odoo web.base.url must be a public HTTPS URL (required for TwiML webhook)
""",
    "author": "VeData Group",
    "license": "LGPL-3",
    "website": "https://vedata.cl",
    "depends": ["base"],
    "external_dependencies": {},
    "images": ["static/description/images/cover.png"],
    # post_init_hook removed: all access rights are declared in the CSV
    "data": [
        "security/ir.model.access.csv",
        "views/twilio_config_views.xml",
        "views/twilio_sms_views.xml",
        "views/twilio_call_log_views.xml",
        "views/twilio_dialer_views.xml",
        "data/menu.xml",
    ],
    "installable": True,
    "application": True,
}
