# Security

## Supported versions

The latest release on PyPI receives fixes.

## Reporting a vulnerability

Please do not open a public issue for a security problem. Use GitHub's private
reporting: **Security -> Report a vulnerability** on
[the repository](https://github.com/MohamedRaslan/pyqatouch/security/advisories/new).
It is private between you and the maintainer until a fix is out.

Include what you did, what happened, and the version you were on. You will get an
answer within a week.

## What never goes in an issue

A QA Touch **api-token** and your instance **subdomain** are credentials: the
token is the whole of your access to that instance. Before you paste a command,
a traceback or a response into an issue, replace the subdomain with `acme` and
the token with `...`. If you have already pasted one, revoke it in QA Touch
under **User menu -> Edit profile -> Generate API Key** and report it privately
rather than editing the issue.

## What this package touches

- The QA Touch api-token and subdomain, from a flag, the environment, a `.env`
  file or `~/.config/pyqatouch/config.json` (written with owner-only
  permissions).
- The QA Touch API over HTTPS, at `https://api.qatouch.com/api/v1/`, or at
  `QATOUCH_BASE_URL` when you set one. The domain headers go only to that host
  or to `qatouch.com`.
- Files you explicitly pass for upload: defect screenshots, run-result
  attachments and the CSV import.

It does not phone home, does not collect telemetry, and writes nowhere except the
config file and the files you name.
