# Security Guidelines

Prefer a secret manager or environment variables; validate required secrets at startup. Before each commit check the staged delta for embedded secrets. For suspected secrets or exposure, follow `code-quality-gate` §1 immediately. For requests, user input or data access, apply §4 before committing.
