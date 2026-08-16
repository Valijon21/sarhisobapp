<template>
  <div class="auth-page-wrap">
    <div class="auth-container card-glass">
      <div class="brand-header">
        <h1 class="logo">Sarhisob</h1>
        <p class="subtitle">Faollik va eslatmalar bo'yicha shaxsiy yordamchingiz</p>
      </div>

      <div class="auth-form" id="register-init">
        <h2 class="form-title">Ro'yxatdan o'tish</h2>
        <p class="form-desc">
          Sarhisob ilovasida ro'yxatdan o'tish Telegram botimiz orqali juda oson va mutlaqo xavfsiz tartibda amalga oshiriladi:
        </p>

        <div class="registration-steps">
          <div class="reg-step">
            <span class="step-num">1</span>
            <div class="step-body">
              <strong>Telegram botimizga o'ting:</strong>
              <div class="bot-link-card">
                <a href="https://t.me/Sarhisob_app_bot" target="_blank" class="bot-link-btn">
                  <span class="tg-icon">✈</span> @Sarhisob_app_bot Telegram Bot
                </a>
              </div>
            </div>
          </div>

          <div class="reg-step">
            <span class="step-num">2</span>
            <div class="step-body">
              Botga kirib <strong>/start</strong> buyrug'ini yuboring. Tizim sizni avtomatik ro'yxatdan o'tkazadi va kirish kodini beradi.
            </div>
          </div>

          <div class="reg-step">
            <span class="step-num">3</span>
            <div class="step-body">
              Olingan kod yordamida kirish sahifasidan foydalanib tizimga kiring.
            </div>
          </div>
        </div>

        <router-link to="/login" class="btn-auth-action btn-go-login">
          Kirish sahifasiga o'tish
        </router-link>
      </div>
    </div>
  </div>
</template>

<script>
export default {
  name: 'RegisterView'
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
  max-width: 460px;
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
  color: #c3d1e6;
  line-height: 1.6;
  margin: 0;
}

.registration-steps {
  display: flex;
  flex-direction: column;
  gap: 1.25rem;
  margin: 0.5rem 0;
}

.reg-step {
  display: flex;
  gap: 1rem;
  align-items: flex-start;
}

.step-num {
  width: 28px;
  height: 28px;
  background: linear-gradient(135deg, #2dd4bf, #6366f1);
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 0.85rem;
  font-weight: bold;
  color: white;
  flex-shrink: 0;
}

.step-body {
  font-size: 0.9rem;
  line-height: 1.5;
  color: #94a3b8;
}

.bot-link-card {
  margin-top: 0.5rem;
}

.bot-link-btn {
  display: inline-flex;
  align-items: center;
  gap: 0.5rem;
  color: #2dd4bf;
  background: rgba(45, 212, 191, 0.08);
  border: 1px solid rgba(45, 212, 191, 0.25);
  padding: 0.5rem 1rem;
  border-radius: 8px;
  font-size: 0.88rem;
  font-weight: 600;
  text-decoration: none;
  transition: all 0.2s ease;
  margin-top: 0.4rem;
}

.bot-link-btn:hover {
  background: rgba(45, 212, 191, 0.15);
  border-color: #2dd4bf;
  transform: translateY(-1px);
}

.tg-icon {
  font-size: 1rem;
}

.btn-auth-action {
  background: linear-gradient(135deg, #2dd4bf 0%, #6366f1 100%);
  color: #fff;
  border: none;
  font-weight: 600;
  padding: 0.85rem;
  border-radius: 10px;
  cursor: pointer;
  font-size: 1rem;
  display: flex;
  justify-content: center;
  align-items: center;
  gap: 0.75rem;
  transition: all 0.3s;
  text-decoration: none;
}

.btn-auth-action:hover {
  transform: translateY(-1px);
  box-shadow: 0 4px 15px rgba(45, 212, 191, 0.3);
}

.btn-go-login {
  margin-top: 0.5rem;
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
  .step-num {
    width: 24px !important;
    height: 24px !important;
    font-size: 0.75rem !important;
  }
  .reg-step {
    gap: 0.75rem !important;
  }
}
</style>
