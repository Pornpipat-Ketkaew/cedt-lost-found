# Changelog

All notable changes to this project are documented here.
The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and the project uses [Semantic Versioning](https://semver.org/).

## [Unreleased]

### Added
- Email verification with a 6-digit code (sent through Brevo or Resend). A verified email is needed to post or claim.
- Limits on failed logins (per account and per IP) and on sign-ups (per IP).
- Database migrations with Alembic. Databases made before this are detected and upgraded safely.
- Security headers (Content Security Policy, HSTS, nosniff, Referrer-Policy, Permissions-Policy) on the site and the API.
- Frontend checks in CI: ESLint and Vitest unit tests.
- CodeQL security scanning on every push and weekly; results are in the Security tab.
- Scheduled ping that keeps the free API server awake during the day, so the site opens quickly.

### Fixed
- The health check no longer queries the database. It kept the free Neon database awake all day, which used up its monthly compute hours and took the site down.

### Security
- Staff rights now need a verified email. Before, anyone who signed up first with an address from `STAFF_EMAILS` became staff.

## [1.0.0] - 2026-12-08

First public version.

### Added
- Lost and found posts with an optional photo, created through a step-by-step form with a "check your report" page.
- Search by words and filters for lost/found and category, kept in the URL so a search can be shared.
- Secret detail: a finder records something only the real owner would know, hidden from everyone else.
- Claims with a message and a private proof photo; the poster approves or declines. Approving closes the post and declines the other claims.
- Contact details shared only between the two people after a claim is approved.
- Accounts with bcrypt password hashing and JWT login, an optional allow-list of email domains, and a staff role for TAs set by `STAFF_EMAILS`.
- Photo uploads that are checked, resized and re-saved to remove hidden GPS data, stored in the database so they survive restarts on free hosting.
- Privacy notice and "delete my account" (PDPA).
- 34 backend tests run on PostgreSQL in GitHub Actions, plus a frontend build check.

[Unreleased]: https://github.com/Pornpipat-Ketkaew/cedt-lost-found/compare/v1.0.0...HEAD
[1.0.0]: https://github.com/Pornpipat-Ketkaew/cedt-lost-found/releases/tag/v1.0.0
