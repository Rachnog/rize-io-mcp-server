# Security Policy

## Supported Versions

This project is pre-1.0. Security fixes are applied to the latest `main` branch.

## Reporting a Vulnerability

If you discover a security issue:

1. Do not open a public issue with exploit details.
2. Share a private report with reproduction details and impact.
3. Include affected versions/commits and mitigation ideas if available.

## Secret Handling

- Never commit `.env` or API keys.
- Rotate compromised Rize API keys immediately in Rize Settings > API.
- Review shell history and CI logs when key exposure is suspected.

## Hardening Notes

- The server reads credentials from environment variables only.
- README examples intentionally use placeholders, never real secrets.
