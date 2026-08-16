# Security Requirements

## Baseline
- HTTPS in production
- Secure password hashing
- CSRF protection where applicable
- XSS-safe rendering
- ORM/parameterized queries
- Rate limiting on authentication and sensitive endpoints
- Secure cookies/tokens
- Environment-based secrets
- File upload validation
- Content-type and size limits
- Authorization checks for every object
- Audit logs for sensitive operations

## Privacy
- Minimize stored personal data.
- User data must be isolated.
- Audio/media access must be authorized.
- AI provider payloads must not include unnecessary personal data.
- Provide a deletion strategy for user data.

## Security Review
Security agent must review every major feature before production.
