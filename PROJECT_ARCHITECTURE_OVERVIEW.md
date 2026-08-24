# Esindami — Tizim Arxitekturasi va Loyihaning Ishlash Karta-Sxemasi (System Architecture & Technical Specification)

> **Hujjat turi:** Professional Texnik Hujjatlashtirish  
> **Loyiha nomi:** Esindami (NOVA) — Shaxsiy Unumdorlik va Eslatmalar Ekotizimi  
> **Sana:** 2026-yil  
> **Status:** Ishlab chiqilgan (Production-Ready Architecture)

---

## 1. Loyiha haqida umumiy ma'lumot (Executive Summary)

**Esindami** — foydalanuvchining kunlik unumdorligini oshirish, odatlarni shakllantirish, eslatmalarni o'z vaqtida yetkazish hamda sun'iy intellekt (AI) yordamida topshiriqlarni boshqarishga mo'ljallangan zamonaviy ekotizimdir.

Tizim **"API-First"** arxitekturasi asosida qurilgan bo'lib, uning backendi har qanday mijoz ilovasi (Web SPA, Mobil ilova, Desktop, Telegram Bot) uchun yagona va xavfsiz backend servisi sifatida xizmat qiladi.

---

## 2. Texnologik Stek (Tech Stack)

### 🔹 Backend (Server qismi):
- **Til & Framework:** Python 3.12+ / Django 5.x & Django REST Framework (DRF)
- **Autentifikatsiya:** JWT (JSON Web Tokens via `djangorestframework-simplejwt`) + OTP verification
- **Asinxron vazifalar (Background Jobs):** Celery + Redis (Vaqtga bog'langan eslatmalar va bildirishnomalarni yuborish uchun)
- **Ma'lumotlar bazasi:** PostgreSQL (Ishlab chiqish rejimida SQLite)
- **Tizimlararo integratsiya:** Telegram Bot API, Gemini AI Provider, Voice STT/TTS adapters

### 🔹 Frontend (Mijoz qismi):
- **Framework & Build tool:** Vue 3 (Composition API) + Vite
- **State Management:** Pinia (Markazlashtirilgan reaktiv holatlar boshqaruvi)
- **Routing:** Vue Router (Smart Navigation Guards)
- **Stil va UI:** Vanilla CSS + Tailwind CSS (Responsive va Dark mode qo'llab-quvvatlovchi)
- **HTTP Client:** Axios (Interceptors orqali Avto-Token va Timezone biriktirish)

---

## 3. High-Level Tizim Diagrammasi

```text
+-----------------------------------------------------------------------+
|                           MIJOZ QISMI (CLIENTS)                       |
|  +---------------------+   +---------------------+   +-------------+  |
|  |  Vue 3 Web App      |   |  Mobil App (Kelajak)|   | Telegram Bot|  |
|  |  (SPA + Pinia)      |   |  (Capacitor/Native) |   |  Client     |  |
|  +----------+----------+   +----------+----------+   +------+------+  |
+-------------|-------------------------|---------------------|---------+
              | HTTPS / REST API        | HTTPS / REST API    |
              v                         v                     v
+-----------------------------------------------------------------------+
|                          BACKEND (DJANGO REST API)                    |
|                                                                       |
|  +-----------------+  +------------------+  +----------------------+  |
|  | accounts App    |  | habits App       |  | calendar_events App  |  |
|  | - User & Profile|  | - Streaks & Logs |  | - Schedules & Events |  |
|  +-----------------+  +------------------+  +----------------------+  |
|  +-----------------+  +------------------+  +----------------------+  |
|  | reminders App   |  | ai_assistant App |  | voice_services App   |  |
|  | - RRule Engine  |  | - Gemini Adapter |  | - STT / TTS          |  |
|  +-----------------+  +------------------+  +----------------------+  |
|  +-----------------+  +------------------+  +----------------------+  |
|  | notes App       |  | notifications App|  | common App           |  |
|  | - Attachments   |  | - Telegram & Push|  | - Middleware & UTC   |  |
|  +-----------------+  +------------------+  +----------------------+  |
+------------------------------+----------------------------------------+
                               |
              +----------------+----------------+
              |                                 |
              v                                 v
     +-----------------+               +-------------------+
     | PostgreSQL DB   |               | Redis Broker      |
     | (Asosiy Baza)   |               +---------+---------+
     +-----------------+                         |
                                                 v
                                       +-------------------+
                                       | Celery Worker &   |
                                       | Celery Beat       |
                                       +-------------------+
```

---

## 4. Backend Modullari va Ularning Vazifalari (Domain Apps)

Backend modullari **Monolitchi izolyatsiya (Strict Isolation)** prinsipi bo'yicha mustaqil Django ilovalariga bo'lingan:

1. **`accounts` (Foydalanuvchilar va Autentifikatsiya):**
   - Custom User model va `UserProfile`.
   - JWT orqali tizimga kirish (`access` va `refresh` tokenlar).
   - OTP (Bir martalik kod) orqali parolni tiklash va telefon/email tasdiqlash.
   - Foydalanuvchining individual vaqt mintaqasini (`timezone`) saqlash.

2. **`reminders` (Eslatmalar Tizimi Engine):**
   - Bir martalik va takrorlanuvchi eslatmalarni yaratish (Kunlik, Haftalik, Oylik, RRule qoidalari).
   - Har bir eslatmaning holatini boshqarish (`PENDING`, `TRIGGERED`, `COMPLETED`, `MISSED`).

3. **`habits` (Odatlarni Kuzatish Tizimi):**
   - Odatlarni shakllantirish, har kunlik bajarganlikni belgilash (`HabitCompletion`).
   - "Streak" (uzluksiz kunlar ketma-ketligi) va umumiy statistika hisoblagichi.

4. **`calendar_events` (Kalendar va Rejalashtirish):**
   - Kunlik, haftalik va oylik tadbirlarni kalendarda aks ettirish.
   - Eslatmalar va odatlarni bir joyda timeline sifatida integratsiya qilish.

5. **`notes` (Qaydlar va Biriktirmalar):**
   - Boy matnli (Rich text) va teglar bilan belgilangan qaydlar.
   - Audio yozuvlar va fayllarni biriktirish (`attachments`).

6. **`ai_assistant` (Sun'iy Intellekt Yordamchisi):**
   - Gemini API provider abstraksiyasi orqali ishlaydi.
   - Foydalanuvchining unumdorligiga qarab shaxsiy maslahatlar berish va chat muloqotini yuritish.

7. **`voice_services` (Ovozli Xizmatlar):**
   - Ovozli xabarlarni matnga o'girish (STT) va topshiriqlarni avtomatik shakllantirish.

8. **`notifications` (Bildirishnomalar Tizimi):**
   - Eslatma vaqti kelganda xabarni foydalanuvchiga Telegram Bot, Brauzer Audio signali yoki Push Notification orqali yetkazadi.

---

## 5. Eslatmalarni Yetkazish Zanjiri (Core Reliability Pipeline)

Eslatmalarning aniq va o'z vaqtida yetib borishi quyidagi 6 bosqichli zanjir orqali ta'minlanadi:

```text
[1. Topshiriq/Eslatma yaratiladi] 
              │
              ▼
[2. UTC formatida DB ga yoziladi va lokal timezone aniqlanadi]
              │
              ▼
[3. Celery Beat har daqiqada trigger bo'lishi kerak bo'lgan eslatmalarni skanerlaydi]
              │
              ▼
[4. Celery Worker bildirishnomani shakllantiradi (Telegram Bot API / Web Push)]
              │
              ▼
[5. Foydalanuvchiga xabar boradi hamda Frontend brauzerida Ovozli signal chalinadi]
              │
              ▼
[6. Foydalanuvchi bajarilganligini tasdiqlaydi -> Status COMPLETED ga o'tadi]
```

---

## 6. Vaqt Mintaqasi (Timezone) va Xalqaro Standartlar

* **Bazada saqlash:** Barcha sana va vaqtlar bazada qat'iy **UTC** da saqlanadi.
* **Brauzer integratsiyasi:** Frontend har bir HTTP so'rovida `X-Timezone: Asia/Tashkent` sarlavhasini (header) yuboradi.
* **Foydalanuvchi sozlamasi:** Tizimga kirganda foydalanuvchining vaqt mintaqasi uning profiliga avtomatik sinxronlanadi. Bu Celery background workerlariga xabarlarni aynan foydalanuvchining mahalliy vaqtida to'g'ri yuborish imkonini beradi.

---

## 7. Frontend Arxitekturasi (Vue 3 / Pinia)

Frontend Single Page Application (SPA) arxitekturasiga ega bo'lib, o'z ichiga quyidagilarni oladi:

- **Pinia Stores (`src/stores/`):**
  - `auth.js` — Foydalanuvchi seanslari, JWT tokenlarni saqlash va yangilash.
  - `habits.js` — Odatlar ro'yxati va streak ko'rsatkichlari.
  - `reminders.js` — Eslatmalarning real-time holatlari.
  - `toast.js` — Xatoliklar va bildirishnomalarni ekranga chiqarish.
- **Axios Interceptor (`src/services/api.js`):**
  - Har bir so'rovga `Authorization: Bearer <token>` va `X-Timezone` avtomatik biriktiriladi.
  - Token muddati tugaganda foydalanuvchini qayta login sahifasiga yo'naltiradi.

---

## 8. Xavfsizlik (Security) va Unumdorlik

1. **JWT & OTP Protection:** Har bir shaxsiy resurs faqat tegishli foydalanuvchiga tegishliligiga backend darajasida tekshiriladi (`request.user`).
2. **CORS & CSRF:** Backendda faqat ruxsat berilgan domenlarga so'rov yuborishga ruxsat berilgan.
3. **Idempotent Background Jobs:** Celery vazifalari bir necha marta qayta takrorlansa ham bir xil eslatmani foydalanuvchiga ikki marta yubormaydi.

---

## 9. Kelajakda Mobil va Boshqa Platformalarga Kengayish (Scalability)

Backend **API-First** standarti asosida qurilgani sababli:
- **Mobil ilova (iOS & Android):** Hozirgi backend API va ma'lumotlar bazasini o'zgartirmasdan, **Capacitor** yoki **React Native / Flutter** orqali osongina ulab chiqarish mumkin.
- **Desktop ilova:** Electron.js yoki Tauri yordamida ishga tushirish imkoniyati mavjud.

---
*Ushbu hujjat Esindami loyihasi texnik arxitekturasining to'liq va rasmiy tavsifidir.*
