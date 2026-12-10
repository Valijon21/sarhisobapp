# Sarhisob — Personal Productivity & AI Voice Assistant

Sarhisob is a next-generation personal productivity engine designed to bridge the gap between structured task management, habit tracking, and artificial intelligence. Built with an API-first approach, the system integrates a robust scheduler and reminder pipeline with an advanced Web-based UI and a state-of-the-art voice assistant (Yasmina AI).

---

## 🚀 Key Features

*   **Task Management**: Comprehensive CRUD pipelines for personal, project-based, and repeating tasks.
*   **Habit Tracker**: Track progress on daily, weekly, or custom frequency habits with streaks and completion analytics.
*   **AI Voice Assistant (Yasmina AI)**: Custom-built natural language understanding (NLU) supporting Uzbek (Latin/Cyrillic), real-time streaming text-to-speech, and desktop global hotkeys.
*   **Intelligent Reminder Pipeline**:
    `Task/Habit -> Scheduler -> Celery Beat Worker -> Real-Time Notification -> User Audio/Visual Alert`
*   **Interactive Calendar View**: Full monthly/weekly calendar integration showing upcoming tasks, deadlines, and active habits.

---

## 🛠️ Technology Stack

### Backend
*   **Framework**: Python, Django, Django Rest Framework (DRF)
*   **Task Queue**: Celery (with Redis as message broker)
*   **Database**: SQLite (for development), PostgreSQL/MySQL compatible
*   **Logging**: Structured logging using `structlog`
*   **NLU/AI**: OpenAI/Gemini API integration

### Frontend
*   **Framework**: Vue 3 (Composition API)
*   **Build Tool**: Vite
*   **State Management**: Pinia
*   **Routing**: Vue Router
*   **UI Components**: Custom Vanilla CSS components, Lucide Vue icons
*   **Testing**: Vitest for unit/component testing, Happy DOM

---

## 📁 Repository Structure

```text
├── backend/                  # Django backend application
│   ├── accounts/             # User authentication and profile management
│   ├── ai_assistant/         # AI models and view handler logic
│   ├── calendar_events/      # Calendar logic and endpoints
│   ├── habits/               # Habit tracker core apps
│   ├── notes/                # Note taking and memos
│   ├── reminders/            # Reminder serialization and triggers
│   ├── voice_services/       # TTS, STT, and voice provider abstraction
│   └── config/               # Django project settings and URLs
├── frontend/                 # Vue 3 frontend application
│   ├── src/
│   │   ├── components/       # Visual UI components
│   │   ├── views/            # Dashboard, Habits, Assistant, Calendar, Notes Views
│   │   ├── store/            # Pinia state stores
│   │   └── tests/            # Vitest unit test files
│   └── package.json
├── docs/                     # Architectural decisions, requirements, and roadmaps
└── README.md                 # Project entry point
```

---

## 💻 Getting Started

### Prerequisites
*   Python 3.10+
*   Node.js 18+
*   Redis server (running locally on port 6379 for Celery)

### Backend Setup
1. Navigate to the backend folder:
   ```bash
   cd backend
   ```
2. Create and activate a Virtual Environment:
   ```bash
   python -m venv venv
   # On Windows:
   venv\Scripts\activate.bat
   # On macOS/Linux:
   source venv/bin/activate
   ```
3. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
4. Run migrations:
   ```bash
   python manage.py migrate
   ```
5. Start the development server:
   ```bash
   python manage.py runserver
   ```
6. Start Celery worker & beat (in a separate terminal):
   ```bash
   celery -A config worker --loglevel=info
   celery -A config beat --loglevel=info
   ```

List endpoints for tasks, notes, media assets, habits, calendar events, reminders, notifications, search, and AI conversations accept `?page=1`. When a page is requested, the response contains `count`, `next`, `previous`, and `results`. Requests without `page` continue receiving the existing arrays.

### Telegram reminder delivery

For Telegram login, run `python manage.py run_telegram_bot` alongside the backend with the same database, `SECRET_KEY`, and a public HTTPS `FRONTEND_LOGIN_URL`. The bot sends an OTP and a signed Login link. Users open the link and enter the OTP on the website. Use a separate token and a public HTTPS preview URL when testing bot polling locally.

Set `TELEGRAM_BOT_TOKEN` in the backend and worker environment. The recipient must open a private chat with the bot and enable Telegram notifications in Sarhisob. Run one Celery beat scheduler with the workers. Beat scans for due reminders every 15 seconds and recovers pending delivery jobs every 30 seconds.

Deploy the database migrations before starting the updated workers. Existing simulated deliveries are kept as unverified and are never replayed automatically. In Django Admin, **Notification deliveries** lists each attempt and Telegram's message ID when the API confirms delivery. The worker retries rate limits and connection timeouts up to three attempts. An interrupted worker or ambiguous Telegram response leaves the delivery in `unknown` for review.

To enable SMTP delivery, configure `EMAIL_HOST`, `EMAIL_PORT`, `DEFAULT_FROM_EMAIL`, and the provider credentials when required. Users need a deliverable email address and email notifications enabled. For browser push, configure `WEB_PUSH_PUBLIC_KEY`, `WEB_PUSH_PRIVATE_KEY`, and `WEB_PUSH_SUBJECT`, serve the site over HTTPS, and enroll the browser from notification settings. Only active sessions receive browser push.

For a staging release, use a dedicated PostgreSQL database, Redis instance, bot account, and test recipient. Enable HTTPS redirect, secure cookies, and HSTS after verifying HTTPS on the staging hostname. Set `SECURE_HSTS_INCLUDE_SUBDOMAINS` and `SECURE_HSTS_PRELOAD` only when the domain is ready for those policies. Enable `TRUST_PROXY_HTTPS` only behind a proxy that overwrites the forwarded protocol header. Run `python manage.py check --deploy` with the staging configuration before running migrations and starting the worker and beat.

### Frontend Setup
1. Navigate to the frontend folder:
   ```bash
   cd frontend
   ```
2. Install package dependencies:
   ```bash
   npm install
   ```
3. Start the Vite dev server:
   ```bash
   npm run dev
   ```

---

## 🧪 Testing

The codebase maintains strict quality control with parallel test execution.

### Backend Tests
Run the Django unit test suite inside the backend environment:
```bash
python manage.py test
```

### Frontend Tests
Run Vitest unit tests inside the frontend folder:
```bash
npm run test:unit
```

---

## 🇺🇿 Hujjatlar (Uzbek Translations)
Loyihani sozlash, uning arxitekturasi va foydalanish qo'llanmalari haqida o'zbek tilida batafsil ma'lumot olish uchun quyidagi qo'llanmalarga o'ting:
*   [Foydalanuvchi Qo'llanmasi (User Guide Uz)](USER_GUIDE_UZ.md)
*   [Dastur Arxitekturasi (Architecture)](PROJECT_ARCHITECTURE_OVERVIEW.md)
*   [Android Mobil Dastur (Android Guide)](android.md)

### Running the bot, worker and beat on a Linux server

`deploy/systemd/` has one unit per process. They assume the code in `/opt/sarhisob`, a virtualenv in `/opt/sarhisob/venv` and a `sarhisob` system user; change those paths if yours differ.

```bash
sudo cp deploy/systemd/sarhisob-*.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable --now sarhisob-bot sarhisob-worker sarhisob-beat
journalctl -u sarhisob-bot -f
```

Run exactly one `sarhisob-beat` and one `sarhisob-bot` per bot token: two pollers on the same token break each other.
