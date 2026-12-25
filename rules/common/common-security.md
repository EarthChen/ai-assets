# Security Guidelines

Use a secret manager or environment variables and validate required secrets at startup. Before each commit check the staged delta for embedded secrets. For requests, user input or data access, apply `code-quality-gate` §4 before committing. On exposure, pause affected operations and follow §1 within the existing authorization.
