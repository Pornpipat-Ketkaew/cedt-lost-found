"""Sending the 6-digit email verification code.

Which service is used depends on EMAIL_PROVIDER (see config.py). Both real
services are called over HTTPS with the standard library, so there is no
extra package to install.
"""
import json
import logging
import urllib.request

import config

log = logging.getLogger("lostfound.mail")

# With EMAIL_PROVIDER=console, the last code for each address is kept here
# (as well as printed), so local testing and the test suite can read it.
console_outbox: dict[str, str] = {}


class EmailError(Exception):
    pass


def _subject_and_text(name: str, code: str) -> tuple[str, str]:
    subject = f"{code} is your CEDT Lost & Found code"
    text = (
        f"Hi {name},\n\n"
        f"Your verification code is {code}. It expires in 15 minutes.\n\n"
        "If you didn't create an account on CEDT Lost & Found, you can ignore this email.\n"
    )
    return subject, text


def _post_json(url: str, headers: dict, body: dict) -> None:
    request = urllib.request.Request(
        url,
        data=json.dumps(body).encode(),
        headers={"Content-Type": "application/json", "Accept": "application/json", **headers},
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=10) as response:
            if response.status >= 300:
                raise EmailError(f"Email service answered {response.status}")
    except OSError as err:  # URLError and HTTPError are both OSError
        raise EmailError(str(err)) from err


def send_code(email: str, name: str, code: str) -> None:
    subject, text = _subject_and_text(name, code)
    provider = config.EMAIL_PROVIDER

    if provider == "console":
        console_outbox[email] = code
        log.warning("Verification code for %s: %s", email, code)
    elif provider == "resend":
        _post_json(
            "https://api.resend.com/emails",
            {"Authorization": f"Bearer {config.EMAIL_API_KEY}"},
            {"from": config.EMAIL_FROM, "to": [email], "subject": subject, "text": text},
        )
    elif provider == "brevo":
        sender_name, _, sender_email = config.EMAIL_FROM.rpartition("<")
        _post_json(
            "https://api.brevo.com/v3/smtp/email",
            {"api-key": config.EMAIL_API_KEY},
            {
                "sender": {"name": sender_name.strip() or "CEDT Lost & Found", "email": sender_email.strip("> ")},
                "to": [{"email": email, "name": name}],
                "subject": subject,
                "textContent": text,
            },
        )
    else:
        raise EmailError(f"Unknown EMAIL_PROVIDER {provider!r}")
