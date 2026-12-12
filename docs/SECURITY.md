# LIFEOS AI Security Notes

## Secret handling

- Keep API keys in `.env`.
- Do not commit `.env`.
- Use `.env.example` for placeholders only.
- Never log API keys or private prompts.

## Current limitations

LIFEOS AI is a local/single-user application. It does not provide authentication or authorization. It should not be deployed as a public multi-user service until authentication, authorization, per-user data isolation, and deployment controls are added.

## API exposure

The backend currently uses a restricted CORS origin list configured through `CORS_ORIGINS`. Add only trusted frontend origins.

## Database

SQLite is local application data. `data/lifeos.db` must remain outside source control. Back up it before migrations or destructive operations.
