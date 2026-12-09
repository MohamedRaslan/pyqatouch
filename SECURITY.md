# Security

## Supported versions

The latest release on PyPI receives fixes.

## Reporting a vulnerability

Please do not open a public issue for a security problem. Use GitHub's private
reporting: **Security -> Report a vulnerability** on
[the repository](https://github.com/MohamedRaslan/pyqatouch/security/advisories/new).

Include what you did, what happened, and the version you were on. You will get
an answer within a week.

## What this package touches

- The QA Touch api-token and domain, from a flag, the environment, a `.env` file
  or `~/.config/pyqatouch/config.json` (written with owner-only permissions).
- The QA Touch API over HTTPS, at `https://api.qatouch.com/api/v1/`.
- Files you explicitly pass for upload: defect screenshots, run-result
  attachments, and the CSV import.

It does not phone home, does not collect telemetry, and does not write anywhere
except the config file and the files you name.
