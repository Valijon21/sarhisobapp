<template>
  <div class="auth-page-wrap">
    <div class="auth-container card-glass">
      <div class="brand-header">
        <div class="logo-container">
          <svg
            class="brand-svg"
            viewBox="0 0 24 24"
            fill="none"
            stroke="currentColor"
            stroke-width="2.5"
            stroke-linecap="round"
            stroke-linejoin="round"
          >
            <polyline points="22 12 18 12 15 21 9 3 6 12 2 12" />
          </svg>
          <h1 class="logo">
            Sarhisob
          </h1>
        </div>
        <p class="subtitle">
          Faollik va eslatmalar bo'yicha shaxsiy yordamchingiz
        </p>
      </div>

      <form
        id="login-otp-verify"
        class="auth-form"
        @submit.prevent="handleVerifyOTP"
      >
        <h2 class="form-title">
          Tizimga kirish
        </h2>
        <p
          v-if="linkLoggingIn"
          class="bot-card-text"
          role="status"
        >
          Telegram orqali kirilmoqda…
        </p>

        <!-- Highlighted Telegram Bot Link Card -->
        <div class="bot-info-card">
          <div class="bot-card-icon">
            ✈
          </div>
          <div class="bot-card-body">
            <span class="bot-card-title">Telegramdan kod olish</span>
            <p class="bot-card-text">
              Kirish kodini olish uchun
              <a
                href="https://t.me/Sarhisob_app_bot"
                target="_blank"
                class="bot-card-link"
              >@Sarhisob_app_bot</a>
              botini oching, <strong>/start</strong> tugmasini bosing va kelgan xabardagi <strong>Saytga kirish</strong> tugmasini bosing.
            </p>
          </div>
        </div>

        <div
          v-if="loginTicket"
          class="input-group"
        >
          <label
            for="otp-field"
            class="input-label"
          >Kirish kodi (OTP)</label>
          <input
            id="otp-field"
            v-model="otpCode"
            type="text"
            name="otp_code"
            autocomplete="one-time-code"
            inputmode="numeric"
            placeholder="######"
            maxlength="6"
            pattern="[0-9]{6}"
            required
            class="input-control code-input"
            :disabled="loading"
          >
        </div>

        <div
          v-if="error"
          class="error-msg"
        >
          {{ error }}
        </div>

        <button
          v-if="loginTicket"
          type="submit"
          class="btn-auth-action"
          :disabled="loading"
        >
          <span
            v-if="loading"
            class="spinner-small"
          />
          {{ loading ? "Tasdiqlanmoqda..." : "Tizimga kirish" }}
        </button>

        <div class="auth-footer">
          <span>Hisobingiz yo'qmi?</span>
          <router-link
            to="/register"
            class="auth-link"
          >
            Ro'yxatdan o'tish
          </router-link>
        </div>
      </form>
    </div>
  </div>
</template>

<script>
import { useAuthStore } from '../stores/auth';

export default {
  name: 'LoginView',
  setup() {
    const authStore = useAuthStore();
    return { authStore };
  },
  data() {
    return {
      otpCode: '',
      loading: false,
      linkLoggingIn: false,
      error: null
    };
  },
  computed: {
    loginTicket() {
      const ticket = this.$route.query?.login;
      return typeof ticket === 'string' ? ticket : '';
    }
  },
  async mounted() {
    const token = this.$route.query?.token;
    if (typeof token !== 'string' || !token) return;
    // Drop the one-time token from the address bar and history before using it.
    this.$router.replace({ query: { ...this.$route.query, token: undefined } });
    this.linkLoggingIn = true;
    try {
      await this.authStore.telegramLinkLogin(token);
      this.$router.push('/');
    } catch (err) {
      const error = err.response?.data?.error;
      this.error = (typeof error === 'string' ? error : null) || 'Login havolasi ishlamadi. Kod bilan kiring yoki botdan yangi havola oling.';
    } finally {
      this.linkLoggingIn = false;
    }
  },
  methods: {
    async handleVerifyOTP() {
      if (!this.loginTicket || this.loading) return;
      this.error = null;
      this.loading = true;
      try {
        await this.authStore.verifyOTP(this.loginTicket, this.otpCode);
        this.$router.push('/');
      } catch (err) {
        const error = err.response?.data?.error;
        this.error = (typeof error === 'string' ? error : error?.[0]) || 'Tasdiqlash kodi noto\'g\'ri yoki muddati o\'tgan.';
      } finally {
        this.loading = false;
      }
    }
  }
};
</script>

<style scoped>
.auth-page-wrap {
  min-height: 100vh;
  background: #0b0f19;
  position: relative;
  overflow: hidden;
  display: flex;
  justify-content: center;
  align-items: center;
  padding: 1.5rem;
  color: #f1f3f9;
  font-family: 'Outfit', sans-serif;
  box-sizing: border-box;
}

/* Premium Animated Aurora Glow */
.auth-page-wrap::before,
.auth-page-wrap::after {
  content: "";
  position: absolute;
  width: 500px;
  height: 500px;
  border-radius: 50%;
  background: radial-gradient(circle, rgba(56, 189, 248, 0.12) 0%, rgba(99, 102, 241, 0.04) 50%, transparent 100%);
  filter: blur(85px);
  z-index: 1;
  pointer-events: none;
  animation: float-aurora 25s infinite alternate ease-in-out;
}

.auth-page-wrap::before {
  top: -150px;
  left: -150px;
}

.auth-page-wrap::after {
  background: radial-gradient(circle, rgba(20, 184, 166, 0.1) 0%, rgba(139, 92, 246, 0.04) 60%, transparent 100%);
  right: -100px;
  bottom: -100px;
  animation-delay: -10s;
  animation-duration: 35s;
}

@keyframes float-aurora {
  0% {
    transform: translate(0, 0) scale(1);
  }
  50% {
    transform: translate(120px, 80px) scale(1.15);
  }
  100% {
    transform: translate(-60px, -100px) scale(0.9);
  }
}

.auth-container {
  width: 100%;
  max-width: 440px;
  padding: 3rem 2.5rem;
  box-sizing: border-box;
  display: flex;
  flex-direction: column;
  gap: 2rem;
  z-index: 2;
}

.card-glass {
  background: rgba(15, 23, 42, 0.45);
  backdrop-filter: blur(20px);
  border: 1px solid rgba(255, 255, 255, 0.05);
  border-radius: 24px;
  box-shadow: 0 10px 40px 0 rgba(0, 0, 0, 0.4);
}

.brand-header {
  text-align: center;
  display: flex;
  flex-direction: column;
  gap: 0.5rem;
}

.logo-container {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 0.75rem;
  margin-bottom: 0.25rem;
}

.brand-svg {
  width: 34px;
  height: 34px;
  color: #2dd4bf;
  filter: drop-shadow(0 0 10px rgba(45, 212, 191, 0.4));
  animation: float-svg 4s ease-in-out infinite;
}

@keyframes float-svg {
  0%, 100% { transform: translateY(0); }
  50% { transform: translateY(-4px); }
}

.logo {
  font-size: 2.4rem;
  font-weight: 800;
  margin: 0;
  letter-spacing: -0.5px;
  background: linear-gradient(135deg, #2dd4bf 0%, #6366f1 100%);
  -webkit-background-clip: text;
  -webkit-text-fill-color: transparent;
}

.subtitle {
  color: #94a3b8;
  font-size: 0.85rem;
  margin: 0;
  line-height: 1.4;
}

.auth-form {
  display: flex;
  flex-direction: column;
  gap: 1.5rem;
}

.form-title {
  font-size: 1.4rem;
  font-weight: 700;
  margin: 0;
  color: #f8fafc;
}

/* Telegram bot card info highlights */
.bot-info-card {
  display: flex;
  gap: 1rem;
  padding: 1.1rem;
  background: rgba(56, 189, 248, 0.07);
  border: 1px solid rgba(56, 189, 248, 0.2);
  border-radius: 12px;
  box-shadow: 0 4px 15px rgba(56, 189, 248, 0.05);
  align-items: flex-start;
}

.bot-card-icon {
  font-size: 1.2rem;
  color: #38bdf8;
  background: rgba(56, 189, 248, 0.15);
  width: 32px;
  height: 32px;
  border-radius: 8px;
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
}

.bot-card-body {
  display: flex;
  flex-direction: column;
  gap: 0.25rem;
  text-align: left;
}

.bot-card-title {
  font-size: 0.9rem;
  font-weight: 700;
  color: #f8fafc;
}

.bot-card-text {
  font-size: 0.8rem;
  line-height: 1.45;
  color: #cbd5e1;
  margin: 0;
}

.bot-card-link {
  color: #38bdf8;
  font-weight: 700;
  text-decoration: none;
  border-bottom: 1.5px dashed rgba(56, 189, 248, 0.3);
  transition: all 0.2s;
}

.bot-card-link:hover {
  color: #7dd3fc;
  border-bottom-color: #7dd3fc;
}

.input-group {
  display: flex;
  flex-direction: column;
  gap: 0.5rem;
}

.input-label {
  font-size: 0.85rem;
  font-weight: 500;
  color: #cbd5e1;
}

.input-control {
  background: rgba(15, 23, 42, 0.4);
  border: 1px solid rgba(255, 255, 255, 0.08);
  border-radius: 12px;
  padding: 0.85rem 1.25rem;
  color: #f8fafc;
  font-size: 0.95rem;
  outline: none;
  transition: all 0.25s cubic-bezier(0.16, 1, 0.3, 1);
}

.input-control:focus {
  border-color: #38bdf8;
  box-shadow: 0 0 15px rgba(56, 189, 248, 0.2), inset 0 0 5px rgba(56, 189, 248, 0.1);
  background: rgba(15, 23, 42, 0.65);
}

.code-input {
  text-align: center;
  font-size: 1.5rem;
  letter-spacing: 0.5rem;
  font-weight: 700;
}

.error-msg {
  color: #f87171;
  font-size: 0.85rem;
  line-height: 1.4;
}

.btn-auth-action {
  background: linear-gradient(135deg, #2dd4bf 0%, #6366f1 100%);
  color: #fff;
  border: none;
  font-weight: 600;
  padding: 0.9rem;
  border-radius: 12px;
  cursor: pointer;
  font-size: 1rem;
  display: flex;
  justify-content: center;
  align-items: center;
  gap: 0.75rem;
  transition: all 0.3s;
}

.btn-auth-action:disabled {
  opacity: 0.7;
  cursor: not-allowed;
}

.btn-auth-action:hover:not(:disabled) {
  transform: translateY(-1px);
  box-shadow: 0 4px 15px rgba(45, 212, 191, 0.3);
}

.auth-footer {
  display: flex;
  justify-content: center;
  gap: 0.5rem;
  font-size: 0.85rem;
  color: #94a3b8;
  margin-top: 0.5rem;
}

.auth-link {
  color: #2dd4bf;
  text-decoration: none;
  font-weight: 600;
  transition: color 0.2s;
}

.auth-link:hover {
  color: #38bdf8;
}

.spinner-small {
  width: 16px;
  height: 16px;
  border: 2px solid rgba(255, 255, 255, 0.2);
  border-top-color: #ffffff;
  border-radius: 50%;
  animation: spin 0.8s linear infinite;
}

@keyframes spin {
  to { transform: rotate(360deg); }
}

/* Responsive Styles */
@media (max-width: 480px) {
  .auth-page-wrap {
    padding: 0.5rem;
  }
  .auth-container {
    padding: 2.25rem 1.5rem !important;
    border-radius: 20px !important;
    gap: 1.5rem !important;
  }
  .logo {
    font-size: 2rem !important;
  }
  .brand-svg {
    width: 28px !important;
    height: 28px !important;
  }
  .form-title {
    font-size: 1.25rem !important;
  }
  .input-control {
    padding: 0.75rem 1rem !important;
  }
  .bot-info-card {
    padding: 0.85rem !important;
  }
}
</style>
