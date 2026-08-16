<template>
  <div class="auth-page-wrap">
    <div class="auth-container card-glass">
      <div class="brand-header">
        <h1 class="logo">Sarhisob</h1>
        <p class="subtitle">Faollik va eslatmalar bo'yicha shaxsiy yordamchingiz</p>
      </div>

      <form @submit.prevent="handleVerifyOTP" class="auth-form" id="login-otp-verify">
        <h2 class="form-title">Tizimga kirish</h2>
        <p class="form-desc">
          Kirish kodini olish uchun
          <a href="https://t.me/Sarhisob_app_bot" target="_blank" class="bot-inline-link">@Sarhisob_app_bot</a>
          Telegram botimizga kiring va <strong>/start</strong> yoki <strong>/code</strong> buyrug'ini yuboring.
        </p>

        <div class="input-group">
          <label for="otp-field" class="input-label">Kirish kodi (OTP)</label>
          <input
            type="text"
            id="otp-field"
            name="otp_code"
            v-model="otpCode"
            placeholder="######"
            maxlength="6"
            pattern="[0-9]{6}"
            required
            class="input-control code-input"
            :disabled="loading"
          />
        </div>

        <div class="error-msg" v-if="error">{{ error }}</div>

        <button type="submit" class="btn-auth-action" :disabled="loading">
          <span v-if="loading" class="spinner-small"></span>
          {{ loading ? "Tasdiqlanmoqda..." : "Tizimga kirish" }}
        </button>

        <div class="auth-footer">
          <span>Hisobingiz yo'qmi?</span>
          <router-link to="/register" class="auth-link">Ro'yxatdan o'tish</router-link>
        </div>
      </form>
    </div>
  </div>
</template>

<script>
import { useAuthStore } from '../stores/auth';

export default {
  name: 'LoginView',
  data() {
    return {
      otpCode: '',
      loading: false,
      error: null
    };
  },
  setup() {
    const authStore = useAuthStore();
    return { authStore };
  },
  methods: {
    async handleVerifyOTP() {
      this.error = null;
      this.loading = true;
      try {
        await this.authStore.verifyOTP('', this.otpCode);
        this.$router.push('/');
      } catch (err) {
        this.error = err.response?.data?.error || 'Tasdiqlash kodi noto\'g\'ri yoki muddati o\'tgan.';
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
  background: radial-gradient(circle at 10% 20%, rgb(15, 12, 28) 0%, rgb(3, 1, 6) 90%);
  display: flex;
  justify-content: center;
  align-items: center;
  padding: 1.5rem;
  color: #f1f3f9;
  font-family: 'Outfit', sans-serif;
  box-sizing: border-box;
}

.auth-container {
  width: 100%;
  max-width: 440px;
  padding: 3rem 2.5rem;
  box-sizing: border-box;
  display: flex;
  flex-direction: column;
  gap: 2rem;
}

.card-glass {
  background: rgba(255, 255, 255, 0.02);
  backdrop-filter: blur(20px);
  border: 1px solid rgba(255, 255, 255, 0.06);
  border-radius: 20px;
  box-shadow: 0 8px 32px 0 rgba(0, 0, 0, 0.5);
}

.brand-header {
  text-align: center;
  display: flex;
  flex-direction: column;
  gap: 0.5rem;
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
}

.form-desc {
  font-size: 0.9rem;
  color: #94a3b8;
  line-height: 1.5;
  margin: 0;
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
  background: rgba(0, 0, 0, 0.25);
  border: 1px solid rgba(255, 255, 255, 0.1);
  border-radius: 10px;
  padding: 0.85rem 1.25rem;
  color: #f1f3f9;
  font-size: 0.95rem;
  outline: none;
  transition: all 0.3s ease;
}

.input-control:focus {
  border-color: #2dd4bf;
  box-shadow: 0 0 10px rgba(45, 212, 191, 0.2);
}

.tg-input-wrapper {
  display: flex;
  position: relative;
  align-items: center;
}

.tg-prefix {
  position: absolute;
  left: 1.15rem;
  color: #94a3b8;
  font-size: 0.95rem;
  pointer-events: none;
}

.tg-control {
  padding-left: 2.2rem;
  width: 100%;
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
  border-radius: 10px;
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

.bot-inline-link {
  color: #2dd4bf;
  text-decoration: none;
  font-weight: 600;
  border-bottom: 1px dashed rgba(45, 212, 191, 0.4);
  transition: all 0.2s;
}

.bot-inline-link:hover {
  color: #5eead4;
  border-bottom-color: #2dd4bf;
}

.action-row {
  display: flex;
  justify-content: center;
}

.btn-back {
  background: transparent;
  border: none;
  color: #94a3b8;
  font-weight: 500;
  cursor: pointer;
  font-size: 0.9rem;
  transition: color 0.2s;
}

.btn-back:hover {
  color: #f1f3f9;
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
    border-radius: 16px !important;
    gap: 1.5rem !important;
  }
  .logo {
    font-size: 2rem !important;
  }
  .form-title {
    font-size: 1.25rem !important;
  }
  .input-control {
    padding: 0.75rem 1rem !important;
  }
}
</style>
