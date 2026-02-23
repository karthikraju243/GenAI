# Secrets Management

Do not commit `.env` files with secrets. Use a secrets manager for staging/production:

- AWS Secrets Manager or SSM Parameter Store
- Azure Key Vault
- Doppler or 1Password Secrets Automation

## Required secrets

- `GROQ_API_KEY`
- `OPENAI_API_KEY` (for embeddings / optional TTS)
- `JWT_SECRET_KEY`
- `JWT_REFRESH_SECRET_KEY`
- `MINIO_ACCESS_KEY`
- `MINIO_SECRET_KEY`
- `ALPHA_VANTAGE_API_KEY` (optional)
- `NEWS_API_KEY` (optional)

## Rotation policy

- Rotate provider API keys every 30 days.
- Rotate JWT secrets every 90 days with deployment coordination.
- Immediately rotate any key exposed in logs, screenshots, or chats.