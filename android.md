# Android APK Yaratish — Amalga Oshirish Rejasi (Capacitor)

Esindami loyihasining Vue 3 + Vite frontend qismini **Capacitor** texnologiyasi yordamida **Native Android APK** fayliga aylantirish va mobil imkoniyatlarni (bildirishnomalar, ovozli yozib olish, offline rejim) integratsiya qilish rejasi.

---

## 🎯 Texnologik Tanlov: Capacitor (Ionic)

### Nima uchun Capacitor?
1. **100% Kod Qayta Ishlatilishi:** Vue 3, Pinia, Vue Router va CSS dizaynlari o'zgarmasdan ishlaydi.
2. **Native API Kirish:** Android bildirishnomalari (Notification Channels), mikrofonga kirish, haptics (vibratsiya) va kamera.
3. **Yuqori Unumdorlik:** Chromium Android WebView asosida eng so'nggi JavaScript dvigateli ishlatiladi.
4. **Oson Build:** Android Studio va Gradle orqali standart `.apk` hamda Play Store uchun `.aab` yaratish imkoniyati.

---

## 📋 Amalga Oshirish Fazalari

### 📱 Faza 1 — Frontendni Mobil Qurilmalarga Moslashtirish (Mobile Preparation)

Mobil ekranlar va native WebView muhitiga moslashtirish:

- **Viewport & Safe Area:** `viewport-fit=cover` va notch (kamera tirqishi) uchun CSS `env(safe-area-inset-top)` hamda `env(safe-area-inset-bottom)` qo'shish.
- **Android Permissions Meta:** Mikrofondan foydalanish va bildirishnoma ruxsatnomalarini frontend darajasida tekshirish.
- **API Base URL Configuration:** Development (Android Emulator: `http://10.0.2.2:3000` yoki lokal IP `http://192.168.x.x:3000`) va Production (HTTPS domen) uchun `.env.mobile` sozlamalari.

---

### ⚙️ Faza 2 — Capacitor Integratsiyasi va Android Loyihasi (Setup)

Capacitor muhitini sozlash va Android strukturasi yaratish:

1. **Capacitor Paketlarini O'rnatish:**
   ```bash
   npm install @capacitor/core @capacitor/cli @capacitor/android
   ```
2. **Capacitor Initsializatsiyasi:**
   - App Name: `Esindami`
   - App ID: `com.esindami.app`
   - `capacitor.config.json` sozlash (`webDir: "dist"`).
3. **Android Platformasini Qo'shish:**
   ```bash
   npm run build
   npx cap add android
   ```

---

### 🎙️ Faza 3 — Native Qurilma Imkoniyatlari (Native Plugins)

Vazifalar va eslatmalar Android operatsion tizimi bilan uzviy ishlashi uchun:

1. **Eslatmalar uchun Native Local Notifications:**
   - `@capacitor/local-notifications` o'rnatish.
   - Bildirishnoma vaqti kelganda Android Notification Channel orqali tovushli ogohlantirish berish (app yopiq bo'lganda ham ishlaydi).
2. **Ovozli Eslatmalar uchun Native Voice Recording:**
   - `@capacitor/voice-recorder` yoki WebView WebRTC `getUserMedia` ruxsatnomalarini `AndroidManifest.xml` da `RECORD_AUDIO` va `MODIFY_AUDIO_SETTINGS` orqali ta'minlash.
3. **Haptic Feedback & Status Bar:**
   - `@capacitor/haptics` (tugmalar bosilganda vibratsiya hissiyoti).
   - `@capacitor/status-bar` (Android status bar rangini ocean accent ranga moslash).

---

### 📦 Faza 4 — Android Build va APK Generatsiyasi (Packaging & Build)

Android Studio va Gradle buyruqlari orqali APK yaratish:

1. **Android Studio & SDK Tekshiruvi:**
   - Android SDK (API 34 / Android 14) hamda Build Tools tayyorlash.
2. **Sync va Build:**
   ```bash
   npm run build
   npx cap sync android
   ```
3. **Keystore va Sign (Release APK):**
   - Release APK uchun `esindami-release-key.jks` kalit yaratish.
   - Gradle `buildTypes.release` da Signing Config sozlash.
4. **APK Yaratish:**
   - **Debug APK:** `./gradlew assembleDebug` (`app-debug.apk`)
   - **Release APK:** `./gradlew assembleRelease` (`app-release.apk`)

---

### 🧪 Faza 5 — Sinov va QA (Testing & Verification)

1. **Emulatorda Sinash:** Android Studio Emulator (Pixel 7 / Android 14) da ishga tushirish.
2. **Real Qurilmada Sinash:** `.apk` faylni Android telefonga o'rnatib, Telegram OTP, ovoz yozish va eslatma sound notificationlarni tekshirish.
3. **Network & Security Audit:** Backend bilan HTTPS/HTTP ulanish va CORS/JWT token saqlash xavfsizligini tasdiqlash.

---

## 🛠️ Kerakli Tizim Talablari (Prerequisites)

| Dastur | Tavsiya etilgan versiya | Maqsadi |
|--------|------------------------|---------|
| **Node.js** | v18+ yoki v20+ | Frontend build va Capacitor CLI |
| **Android Studio** | Ladybug / Jellyfish (latest) | Android SDK, Emulator va Gradle build |
| **JDK (Java)** | OpenJDK 17 | Android Gradle Plugin uchun |
| **Android SDK** | API 34 (Android 14) | Target SDK version |

---

## 📈 Keyingi Qadamlar

1. **Atrof-muhitni tekshirish:** Kompyuterda `Android Studio` va `JDK 17` o'rnatilganligini tasdiqlash.
2. **Capacitor setup:** Frontend loyihasida Capacitor sozlamalarini boshlash.
