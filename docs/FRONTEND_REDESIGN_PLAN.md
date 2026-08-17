# Frontend Redesign — Reja va Tasklar

> **Maqsad:** Esindami (Sarhisob) ilovasining frontend qismini professional darajada refactor qilish va dizaynni takomillashtirish.
>
> **Branch:** `feature/frontend-redesign`
> **Boshlang'ich commit:** Redesign ishlaridan oldingi barcha holatlar git'da saqlanadi. Istagan payt `git checkout master` orqali qaytish mumkin.

---

## Faza 1 — Arxitektura Refaktoring (Kritik)

Dizayn o'zgartirishlaridan **oldin** kod sifatini oshirish kerak, chunki bu barcha keyingi ishlarni osonlashtiradi.

### TASK-FE-001 — AppLayout komponenti yaratish
- [ ] `src/components/AppHeader.vue` yaratish (logo + desktop nav + mobile hamburger)
- [ ] `src/components/MobileNavOverlay.vue` yaratish (mobil menyu overlay)
- [ ] `src/components/AppLayout.vue` yaratish (header + slot + optional footer)
- [ ] Barcha 7 ta view'dan header/nav kodini olib tashlash va `AppLayout` bilan almashtirish
- [ ] DashboardView, CalendarView, HabitsView, NotesView, AIAssistantView, SearchView, AnalyticsView — hammasini yangilash

### TASK-FE-002 — CSS Design Token tizimi
- [ ] `src/style.css` ga DESIGN.md dagi barcha tokenlarni CSS custom properties sifatida kiritish
- [ ] Har bir view'dagi takroriy stillarni `src/styles/shared.css` ga chiqarish
- [ ] `.widget-card`, `.nav-link`, `.btn`, `.input-field`, `.modal-*`, `.spinner` — umumiy sinflarni markazlashtirish
- [ ] Scoped CSS'da faqat sahifaga xos stillar qoldirish

### TASK-FE-003 — Token headerlarini tozalash
- [ ] Barcha view'lardan `const token = localStorage.getItem(...)` patternini olib tashlash
- [ ] `getHeaders()` helper methodlarini olib tashlash
- [ ] Axios interceptor (auth.js) ga to'liq tayanish
- [ ] Axios import qilish va headerssiz chaqirish

### TASK-FE-004 — Lazy loading routes
- [ ] `router/index.js` dagi statik importlarni dynamic `() => import(...)` ga o'zgartirish
- [ ] Login va Register sahifalaringina eager import qoldirish (auth flow uchun)

---

## Faza 2 — Dizayn Takomillashtirish (Vizual)

### TASK-FE-005 — Sidebar Navigation
- [ ] Desktop: 240px kenglikdagi doimo ko'rinadigan left sidebar
- [ ] Tablet (≤1024px): 64px ikonli collapsed sidebar
- [ ] Mobile (≤768px): Bottom tab bar (5 ta asosiy nav + more)
- [ ] Aktiv sahifani visual indikator bilan belgilash
- [ ] Logo va user avatar sidebarning yuqori qismida

### TASK-FE-006 — Sahifaga xos accent ranglar
- [ ] CSS variable tizimiga per-page accent ranglar qo'shish
- [ ] Dashboard: sky blue, Calendar: violet, Habits: emerald, Notes: amber, AI: pink, Search: teal, Analytics: indigo
- [ ] Har bir AppLayout kontekstida `data-accent` attribute orqali rangni o'zgartirish

### TASK-FE-007 — Skeleton Loading
- [ ] `SkeletonCard.vue` komponenti yaratish (pulse animatsiyali placeholder)
- [ ] `SkeletonList.vue` komponenti yaratish
- [ ] Dashboard, Habits, Notes, Calendar, Analytics — "Yuklanmoqda..." ni skeleton bilan almashtirish

### TASK-FE-008 — Empty State Ilustratsiyalar
- [ ] Har bir empty state uchun SVG illustratsiya yaratish yoki yuklash
- [ ] Vazifalar yo'q, Odatlar yo'q, Qidiruv natijasi yo'q, Eslatmalar yo'q — 4 ta illustratsiya
- [ ] Animatsiyali entry effekt qo'shish

### TASK-FE-009 — Toast Notification tizimi
- [ ] `ToastNotification.vue` global komponenti
- [ ] `useToast()` composable yaratish (success, error, info, warning)
- [ ] Barcha `alert()` va `console.error()` foydalanuvchiga ko'rinadigan toast bilan almashtirish

### TASK-FE-010 — Page Transitions
- [ ] `router-view` ni `<transition>` bilan o'rash
- [ ] Fade yoki slide animatsiyasi qo'shish
- [ ] Route meta orqali transition yo'nalishini boshqarish (olg'a/ortga)

### TASK-FE-011 — Dashboard vizual takomillashtirish
- [ ] Progress ring kartasini kattaroq va markaziy qilish
- [ ] Overdue tasks kartasiga pulsating glow effekt
- [ ] Next Reminder ga countdown timer qo'shish
- [ ] Habit streak uchun animated flame emoji
- [ ] Quick create formani yanada premium qilish

---

## Faza 3 — Yangi sahifalar va funksiyalar

### TASK-FE-012 — Notification Center UI
- [ ] Headerga notification bell ikonka qo'shish (badge count bilan)
- [ ] `NotificationPanel.vue` — dropdown panel notification ro'yxati bilan
- [ ] "Barchasini o'qilgan deb belgilash" tugmasi
- [ ] Real-time yangilanish uchun polling yoki WebSocket tayyorlash

### TASK-FE-013 — Profile va Settings sahifasi
- [ ] `SettingsView.vue` yaratish va router'ga qo'shish
- [ ] Profil ma'lumotlari (ism, telefon, telegram)
- [ ] Timezone sozlamasi
- [ ] Notification preferences
- [ ] Logout tugmasi
- [ ] Settings havolasini sidebar/headerga qo'shish

### TASK-FE-014 — Login sahifasini yaxshilash
- [ ] Animated mesh/aurora gradient fon
- [ ] Logo uchun SVG ikonka yaratish
- [ ] Telegram bot havolasini vizual ajratish (ko'k karta)
- [ ] Input focus effektlarini kuchaytirish

---

## Git Workflow

```
master (hozirgi holat — barcha mavjud funksiyalar ishlaydi)
  └── feature/frontend-redesign (yangi branch)
       ├── commit: "refactor: extract AppLayout component (TASK-FE-001)"
       ├── commit: "refactor: centralize CSS design tokens (TASK-FE-002)"
       ├── commit: "refactor: remove manual token headers (TASK-FE-003)"
       ├── commit: "perf: add lazy loading routes (TASK-FE-004)"
       ├── commit: "feat(ui): add sidebar navigation (TASK-FE-005)"
       ├── ...
       └── commit: "feat(ui): redesign login page (TASK-FE-014)"
```

Har bir task alohida commit sifatida saqlanadi. Xatolik bo'lsa, bitta commitni `git revert` qilish mumkin.

---

## Qaytarish (Rollback) Strategiyasi

| Holat | Buyruq |
|-------|--------|
| Butun redesign'ni bekor qilish | `git checkout master` |
| Bitta taskni bekor qilish | `git revert <commit-hash>` |
| Faqat oxirgi o'zgarishni bekor qilish | `git reset --hard HEAD~1` |
| Branch'ni o'chirish | `git branch -D feature/frontend-redesign` |

---

## Tekshirish rejasi

1. **Har bir task tugagandan keyin** — `npm run dev` bilan vizual tekshirish
2. **Faza 1 tugagandan keyin** — mavjud testlarni ishga tushirish: `cd frontend && npm run lint`
3. **Responsive tekshirish** — Chrome DevTools mobile emulatorida barcha breakpointlarni ko'rish
4. **Foydalanuvchi tekshiruvi** — har bir faza tugagandan keyin foydalanuvchiga preview ko'rsatish
