# Security Policy

## Supported versions

| Version | Supported |
| ------- | --------- |
| 2.0.x   | Yes       |
| 1.x     | No        |

## Reporting a vulnerability

Open a private security advisory on the GitHub repository if you can. Otherwise contact the repository owner through GitHub and include:

- A description of the issue
- Steps to reproduce
- Impact and any suggested fix

Please do not file public issues for undisclosed vulnerabilities.

## Hardening notes

- The container runs as a non-root user.
- No API keys or cloud credentials are required.
- Demo data lives in a local SQLite file.
- CI scans the image with Trivy and publishes an SBOM artifact.
