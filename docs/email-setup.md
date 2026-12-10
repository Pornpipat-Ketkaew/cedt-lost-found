# Setting up verification emails

The API sends a 6-digit code when someone signs up. Render's free plan blocks
the normal email (SMTP) ports, so the code is sent through an email service's
HTTPS API instead. Two free services work out of the box.

| | [Brevo](https://www.brevo.com) | [Resend](https://resend.com) |
| --- | --- | --- |
| Free plan | 300 emails a day ([limits](https://help.brevo.com/hc/en-us/articles/208580669)) | 100 a day, 3,000 a month |
| Without your own domain | Verify one sender address (for example your Gmail) and send to anyone | Can only send to **your own** address ([why](https://resend.com/docs/knowledge-base/403-error-resend-dev-domain)) |
| Best for | This project (no domain needed) | Later, if the project gets its own domain |

## Brevo (recommended)

1. Create a free Brevo account.
2. **Senders, domains & dedicated IPs → Senders → Add a sender.** Use the address the emails should come from and confirm it from the email Brevo sends you.
3. **SMTP & API → API keys → Generate a new API key.** Copy it (it is shown only once).
4. In Render, open the API service → **Environment**, add:

   | Key | Value |
   | --- | --- |
   | `EMAIL_PROVIDER` | `brevo` |
   | `EMAIL_API_KEY` | the key from step 3 |
   | `EMAIL_FROM` | `CEDT Lost & Found <the address from step 2>` |

5. Save. Render restarts the API. Sign up with a test account and check that the code arrives (also check spam).

Emails sent through a service "from" a Gmail address can land in spam, because
Gmail does not authorise other servers to send for it. A domain you own, with
the DNS records the service gives you, fixes this.

## Turning it off

Remove `EMAIL_PROVIDER`. Accounts keep working without a code, but **nobody
gets staff rights**, because staff needs a verified email.

## Local development

Put `EMAIL_PROVIDER=console` in `backend/.env`. The code is printed in the
terminal that runs `uvicorn`.
