<template>
  <div class="not-found-container">
    <div class="not-found-content">
      <div class="error-code">
        404
      </div>
      <h1 class="error-title">
        Sahifa topilmadi
      </h1>
      <p class="error-message">
        Siz qidirayotgan sahifa mavjud emas yoki ko'chirilgan.
      </p>
      <router-link
        to="/"
        class="back-btn"
      >
        Bosh sahifaga qaytish
      </router-link>
    </div>
  </div>
</template>

<script>
export default {
  name: 'NotFoundView'
}
</script>

<style scoped>
.not-found-container {
  display: flex;
  justify-content: center;
  align-items: center;
  min-height: 100vh;
  background: var(--bg-base, #0f172a);
  padding: 2rem;
}

.not-found-content {
  text-align: center;
  max-width: 420px;
}

.error-code {
  font-size: clamp(5rem, 15vw, 8rem);
  font-weight: 900;
  background: linear-gradient(135deg, var(--accent, #38bdf8), var(--accent-alt, #22d3ee));
  -webkit-background-clip: text;
  -webkit-text-fill-color: transparent;
  background-clip: text;
  line-height: 1;
  margin-bottom: 0.5rem;
}

.error-title {
  font-size: 1.5rem;
  font-weight: 700;
  color: #f8fafc;
  margin: 0 0 0.75rem 0;
}

.error-message {
  font-size: 0.95rem;
  color: #94a3b8;
  margin: 0 0 2rem 0;
  line-height: 1.5;
}

.back-btn {
  display: inline-block;
  padding: 0.75rem 2rem;
  background: linear-gradient(135deg, var(--accent, #38bdf8), var(--accent-alt, #22d3ee));
  color: #0f172a;
  font-weight: 700;
  font-size: 0.9rem;
  border-radius: 10px;
  text-decoration: none;
  transition: opacity 0.2s, transform 0.2s;
}

.back-btn:hover {
  opacity: 0.9;
  transform: translateY(-1px);
}
</style>
