# Sarhisob (NOVA) — Foydalanuvchi Qo'llanmasi (User Guide)

> **Hujjat turi:** Texnik va amaliy foydalanish qollanmasi  
> **Loyiha nomi:** Sarhisob (NOVA) — Shaxsiy Unumdorlik va Eslatmalar Ekotizimi  
> **Til:** O'zbekcha (Uzbek)  
> **Format:** Markdown (User-Friendly)

Sarhisob ekotizimiga xush kelibsiz! Ushbu qo'llanma loyihani qanday o'rnatish, sozlash, ishga tushirish va undan samarali foydalanishni eng sodda tilda va bosqichma-bosqich tushuntirib beradi.

---

## 1. Loyiha haqida va Asosiy Imkoniyatlar (Features)

**Sarhisob** — bu shaxsiy unumdorlikni oshirish uchun mo'ljallangan yordamchi tizim bo'lib, quyidagi qonuniyatlar va funksiyalar atrofida qurilgan:

*   **Eslatmalar Diagrammasi (Reminders):** Bir martalik va takrorlanuvchi (kunlik, haftalik, oylik qoidalar - RRule) eslatmalarni boshqarish.
*   **Odatlar Tracker-i (Habits):** Kunlik bajargan odatlaringizni belgilab borish hamda "streak" (uzluksiz kunlar zanjiri)ni kuzatish.
*   **Kelajak Kalendari (Calendar View):** Barcha topshiriq va eslatmalarni rejalashtirilgan kunlar bo'yicha visual tarzda ko'rish.
*   **Sun'iy Intellekt Yordamchisi (AI Assistant):** Google Gemini AI integratsiyasi yordamida shaxsiy maslahat va motivatsiya olish uchun chat.
*   **Ovozli Xizmatlar (Voice Services):** Ovozli xabarlar orqali eslatmalar yaratish (STT - Speech to Text) va ovozli eshittirish (TTS - Text to Speech).
*   **Telegram Bot Integratsiyasi:** Eslatmalarni to'g'ridan-to'g'ri Telegram-da qabul qilish.

---

## 2. Ishga Tushirishdan Oldingi Talablar (Prerequisites)

Tizimni muvaffaqiyatli ishga tushirish uchun kompyuteringizda quyidagi dasturlar o'rnatilgan bo'lishi lozim:

1.  **Python** (kamida 3.12 talab qilinadi)
2.  **Node.js** (kamida 18+ va npm o'rnatilgan bo'lishi kerak)
3.  **Redis** (asinxron eslatmalar va bildirishnoma yuboruvchi Celery xizmati uchun)
4.  **Baza (Database):** SQLite (lokal/ishlab chiqish uchun) yoki PostgreSQL (production/ishlab chiqarish uchun)

---

## 3. Loyihani Ishga Tushirish (Setup & Run Guide)

Loyiha ikkita asosiy qismdan iborat: **Backend** (Django + DRF) va **Frontend** (Vue 3 + Vite).

### 🔹 3.1. Backend (Server qismi) sozlash

1.  **Terminalni oching va backend papkasiga o'ting:**
    ```bash
    cd backend
    ```

2.  **Virtual muhit (virtual environment) yarating va faollashtiring:**
    *   **Windows (PowerShell):**
        ```powershell
        python -m venv venv
        .\venv\Scripts\Activate.ps1
        ```
    *   **Mac / Linux:**
        ```bash
        python3 -m venv venv
        source venv/bin/activate
        ```

3.  **Zarur kutubxonalarni (dependencies) o'rnating:**
    ```bash
    pip install -r requirements.txt
    ```

4.  **Muhit o'zgaruvchilari (Environment Variables) sozlash:**
    Backend papkasida havola etilgan `.env.example` faylini nusxalab, yangi `.env` faylini yarating va quyidagi parametrlarni to'ldiring:
    ```env
    SECRET_KEY=django-insecure-sizning-maxfiy-kalitingiz
    DEBUG=True
    ALLOWED_HOSTS=127.0.0.1,localhost
    DATABASE_URL=sqlite:///db.sqlite3
    CELERY_BROKER_URL=redis://127.0.0.1:6379/0
    CELERY_RESULT_BACKEND=redis://127.0.0.1:6379/0
    GEMINI_API_KEY=sizning_gemini_api_keyingiz
    TELEGRAM_BOT_TOKEN=sizning_telegram_bot_tokeningiz
    ```

5.  **Ma'lumotlar bazasini tayyorlash (Migrations run):**
    ```bash
    python manage.py migrate
    ```

6.  **Admin (Superuser) foydalanuvchisini yaratish:**
    Django admin paneliga va backendga to'liq kirish uchun boshqaruvchi profilini yarating:
    ```bash
    python manage.py createsuperuser
    ```

7.  **Asosiy Django serverini ishga tushirish:**
    ```bash
    python manage.py runserver
    ```
    Server `http://127.0.0.1:8000/` manzilida ish boshlaydi.

8.  **Asinxron va rejalangan eslatmalar uchun Celery-ni ishga tushirish:**
    > [!IMPORTANT]
    > Celery ishlashi uchun kompyuteringizda **Redis** xizmati faol holda ishlayotgan bo'lishi kerak.
    
    Yangi alohida ikkita terminal ochib, virtual muhitni faollashtiring va quyidagi buyruqlarni bering:
    *   **Celery Worker (vazifalarni bajaruvchi):**
        *   Windows uchun:
            ```bash
            celery -A config worker --loglevel=info -P solo
            ```
        *   Linux / macOS uchun:
            ```bash
            celery -A config worker --loglevel=info
            ```
    *   **Celery Beat (vaqtni nazorat qiluvchi rejalashtirgich):**
        ```bash
        celery -A config beat --loglevel=info
        ```

---

### 🔹 3.2. Frontend (Visual dizayn/UI qismi) sozlash

1.  **Yangi terminal ochib, frontend papkasiga o'ting:**
    ```bash
    cd frontend
    ```

2.  **Kutubxonalarni o'rnatish:**
    ```bash
    npm install
    ```

3.  **Muhit sozlamasini yaratish:**
    Frontend papkasidagi `.env.example` faylini nusxalab, `.env` nomli fayl yarating. Ichida quyidagi havola backend server manziliga to'g'ri bog'langanligini tekshiring:
    ```env
    VITE_API_BASE_URL=http://127.0.0.1:8000
    ```

4.  **Tizim interfeysini ishga tushirish (Development Mode):**
    ```bash
    npm run dev
    ```
    Ekrandagi havolani (odatda `http://localhost:5173`) brauzeringizda oching.

---

## 4. Oddiy Foydalanuvchi Uchun Bosqichma-bosqich Ishlatish Qo'llanmasi

Tizim ishga tushganidan so'ng, siz quyidagi amallarni bajarishingiz mumkin:

### 4.1 Ro'yxatdan O'tish va Tizimga Kirish (Authentication)
*   **Ro'yxatdan o'tish:** Telefon raqamingiz yoki emailingiz orqali ro'yxatdan o'tiladi.
*   **OTP Tasdiqlash:** Xavfsizlikni yuqori darajada ushlab turish uchun tizim sizga 6 xonali bir martalik OTP kod yuboradi. Ushbu kodni kiritib profilingizni faollashtirasiz.
*   **Timezone Avtomatik Sinxronizatsiyasi:** Tizim siz joylashgan joyning vaqt mintaqasini avtomatik aniqlaydi (masalan, `Asia/Tashkent`). Bu eslatmalarning to'g'ri vaqtda berilishini ta'minlash uchun juda muhimdir.

### 4.2 Dashboard (Boshqaruv Ekranı)
*   Dashboard-da bugungi rejalaringiz, eng oxirgi eslatmalar va odatlaringiz ro'yxati chiqib turadi.
*   Siz bu yerdan tezkor eslatma qo'shishingiz yoki bajarilgan vazifalarni bitta chek orqali o'chirishingiz yoki yopishingiz mumkin.

### 4.3 Eslatmalar va Vazifalarni Boshqarish (Reminders)
*   **Yangi Eslatma Yaratish:** Topshiriq nomi kiriting, vaqtini belgilang.
*   **Takrorlanuvchanlik (Repeat):** Agar rejaning har haftada takrorlanishini xohlasangiz (`RRule`), uni haftalik yoki kunlik qilib belgilang (masalan: "Har dushanba va payshanba soat 10:00 da dori ichish").
*   **Bajarilganini Tasdiqlash:** Eslatma vaqti kelganda brauzerda audio-signal chalinadi. Vazifani bajarsangiz `Completed` deb belgilashingiz, vaqtini surishingiz (`Snooze`) yoki o'tkazib yuborishingiz (`Skip`) mumkin.

### 4.4 Odatlarni Shakllantirish Tracker-i (Habits)
*   Yaxshi odatlarni shakllantirish uchun ularni ro'yxatga kiriting (masalan: "Kitob o'qish", "Sport bilan shug'ullanish").
*   Har kuni bajarganingizda odat yonginasidagi tugmani bosib tasdiqlang.
*   Tizim sizga uzluksiz ketma-ket bajargan kunlaringizni ("Streak") hisoblab, sizda barqaror odat tizimi shakllanishiga motivatsiya beradi.

### 4.5 AI Yordamchi Chat-i (AI Assistant)
*   Qanday qilib faoliyatni to'g'ri rejalashtirishni bilmayapsizmi?
*   AI Assistant bo'limiga o'ting va chat orqali maslahat so'rang. U sizning topshiriqlaringiz va unumdorligingiz statistikalariga qarab sizga shaxsiy tavsiyalar beradi.

### 4.6 Ovozli Xabarlar (Voice Notes)
*   Qaydlar yozishga vaqtingiz yo'q bo'lsa, ovozli tugmani bosing va topshiriqni gapiring. STT xizmati uni avtomatik tarzda matnga o'girib, eslatmalar ro'yxatiga kirita oladi.

---

## 5. Ko'p Uchraydigan Muammolar va Ularning Yechimlari (Troubleshooting)

| Muammo | Ehtimoliy Sabab | Yechim |
| :--- | :--- | :--- |
| **Backendga so'rovlar bormayapti yoki qizil xatolik berdi** | Django server yoki .env sozlamalari yoqilmagan | `python manage.py runserver` ishlayotganligini va `.env` faylida backend API manziliga to'g'ri link berilganini tekshiring. |
| **Eslatmalarning vaqti kelganda ovoz chiqmadi va signal berilmadi** | Celery yoki Redis o'chib qolgan | Redis tizimi va Celery terminalidagi workerlar (`celery worker` hamda `celery beat`) bexato ishlayotganligiga ishonch hosil qiling. |
| **AI assistant javob bermayapti yoki xato qaytaryapti** | Gemini API kaliti xato kiritilgan yoki yo'q | `.env` faylidagi `GEMINI_API_KEY` parametrini to'g'ri o'rnatilganligini tekshiring. |
| **CORS xatoligi (Cross-Origin Resource Sharing)** | Ruxsat etilmagan IP yoki port ishlatilmoqda | `backend/config/settings.py` ichidagi `CORS_ALLOWED_ORIGINS` ro'yxatida frontend ishlayotgan port hamda domen borligini tekshiring. |

---

## 6. Loyihani Tekshirish va Sinovdan O'tkazish (Automated Tests)

Kod integratsiyasini va barcha tizimlar to'g'ri ishlayotganligini tekshirish uchun burchli testlarni ishga tushiring:

*   **Backend testlarini ishga tushirish:**
    ```bash
    cd backend
    python manage.py test
    ```

*   **Frontend unit testlarini ishga tushirish:**
    ```bash
    cd frontend
    npm run test:unit
    ```

*   **Linter va Formatlashni tekshirish:**
    *   Backend (Ruff): `ruff check .`
    *   Frontend (ESlint): `npm run lint`

Sarhisob ekotizimidan foydalanishda sizga muvaffaqiyatlar tilaymiz! Shaxsiy unumdorlik va qulay odatlarni biz bilan shakllantiring.🚀
