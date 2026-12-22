# Kritva Sim Security Policy

**Repository:** `kritva-sim`
**Security Owner:** the project owner (role; program decision D-032)

## 1. Scope

Reproducible security vulnerabilities in this repository's contracts, JSON Schemas, reference fixtures, conformance suite, status script and CI configuration. The repository holds the simulation artifact and scenario record contracts, the conformance suite in Python (it reads JSON fixtures and listed files; it does not run code from them), the status script and the CI workflows. It holds no simulator, backend or hardware code.

## 2. Do not disclose unfixed vulnerabilities publicly

Please do not put details of an unpatched vulnerability in a public issue, pull request, discussion or post.

## 3. Reporting

Reporting route: GitHub private vulnerability reporting is enabled for this repository (checked 22 December 2026). Use it first: the Security tab, "Report a vulnerability". An end-to-end submission through it has not been tested. If that route is not available to you, contact the Security Owner directly through your existing Kritva channel, say only that you have a security report, and ask for a private place to share the details; do not put details in the first message. If you have no Kritva channel, open an issue in this repository that says only that you have a security report and asks for a private contact; put no details in it.

Include the affected file or commit, a description, steps to reproduce, observed and expected behaviour, the potential impact and any mitigation you know of. Leave out personal, customer, credential or production data.

## 4. What to expect

The Security Owner will make reasonable efforts to acknowledge a valid report, assess it, coordinate a fix and agree disclosure timing. This policy sets no guaranteed deadlines.

## 5. Secrets

Never commit credentials, tokens, private keys or production data. The `secret-scan` workflow scans the full git history with gitleaks on every pull request and push to `main`. If a secret is committed by mistake, tell the Security Owner at once so it can be revoked or rotated.
