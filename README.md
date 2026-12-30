# Telegram CRM

Your private Telegram conversations as a to-do list: who wrote, who still waits for an answer, and what each message is about. It runs on your own computer.

- **Sync** the private chats of the last 30 days through your own Telegram account. Groups, channels and bots are left alone.
- **See who waits.** A message counts as answered when you replied to it, here or on your phone.
- **Answer** from the page. It is sent from your Telegram account.
- **Sort** messages into categories by hand. After ten of them you can train a small model that guesses the category of new ones. It runs on your computer.
- **Categorize with AI**, if you want: one message at a time goes to OpenAI or Anthropic when you press the button. Nothing is sent there otherwise.

Messages arrive when you press **Sync Telegram**. Nothing runs in the background.

## Start it

You need [Docker](https://docs.docker.com/get-docker/), and an app id and hash from <https://my.telegram.org/apps>.

1. Copy the settings: `cp .env.example .env`
2. Fill in `SECRET_KEY`, `POSTGRES_PASSWORD`, `TELEGRAM_API_ID` and `TELEGRAM_API_HASH` in `.env`. The file says how to make the first two.
3. Start: `docker compose up --build`
4. Open <http://localhost:3000>, create your account, and connect Telegram.

The first person to open the page creates the account. After that registration is closed unless you set `ALLOW_REGISTRATION=true`.

## Without Docker

Python 3.10 or newer and Node 22. The data goes into `backend/app.db`.

```bash
cd backend
python3 -m venv .venv
.venv/bin/pip install -r requirements-dev.txt
.venv/bin/alembic upgrade head
.venv/bin/uvicorn app.main:app --reload
```

```bash
cd frontend
npm ci
npm start
```

## Your data

- The Telegram session opens your whole account, so it is stored encrypted, with a key made from `SECRET_KEY`. If you change that key you have to connect Telegram again.
- Everything listens on `localhost` only. If you want to reach it from elsewhere, put a proxy with HTTPS in front.
- Settings has a button that disconnects Telegram and one that deletes your account with all its data. You can also end the session in Telegram under Settings, Devices.

## Tests

```bash
cd backend && .venv/bin/python -m pytest
```

```bash
cd frontend && npm test
```

After you change a model in `backend/app/models`, make a migration with `.venv/bin/alembic revision --autogenerate -m "what changed"`.

## License

MIT, see [LICENSE](LICENSE).
