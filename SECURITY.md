# Security policy

CEDT Lost & Found stores accounts, contact details and proof-of-ownership photos, so security reports are taken seriously.

## Supported versions

Only the latest release and the live deployment (the `main` branch) receive fixes.

## Reporting a vulnerability

Please **do not open a public issue**. Report it privately through **Security → Report a vulnerability** on this repository, with:

- what an attacker could do (for example, see someone else's proof photo or contact details),
- the steps or requests that show it,
- the version or commit you tested.

You can expect a first reply within 7 days. Confirmed problems are fixed in a new release and credited in the changelog unless you prefer to stay anonymous. Please test only against your own local copy or your own accounts, and never access other people's data.

## How the app protects data

- Passwords are hashed with bcrypt; logins use signed JWT tokens with an expiry.
- A post's secret detail is only returned to its poster; proof photos and contact details only to the two people in an approved claim.
- Uploaded images are decoded and re-encoded with Pillow, which removes EXIF data such as GPS location.
- Approving a claim locks the post row, so two claims can't both be approved.
- Users can delete their account and all their posts, claims and photos.
