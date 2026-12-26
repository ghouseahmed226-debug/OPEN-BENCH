# Security Policy

## Reporting a Vulnerability
Do not open public issues for security vulnerabilities or leaked credentials. Contact the maintainer privately via GitHub Security Advisories at `https://github.com/ghouseahmed226-debug/OPEN-BENCH/security/advisories`.

## Security Guarantees in v1.0
- `trust_remote_code` is disabled by default.
- PBKDF2-SHA256 (200,000 iterations) password hashing with random salt.
- HMAC-SHA256 signed bearer tokens with expiration checks.
- No secrets stored in source code or Docker images.
- Community submissions are quarantined as `pending_review` and cannot overwrite trusted benchmark records.
