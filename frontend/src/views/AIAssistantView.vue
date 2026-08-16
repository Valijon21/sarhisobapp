<template>
  <div class="ai-page-wrap">
    <!-- Header -->
    <header class="ai-header">
      <div class="logo-area" @click="$router.push('/')">
        <h1 class="logo">Sarhisob</h1>
        <span class="badge">AI Assistant</span>
      </div>
      <div class="navigation-group">
        <router-link to="/" class="nav-link">Boshqaruv (Dashboard)</router-link>
        <router-link to="/calendar" class="nav-link">Taqvim (Calendar)</router-link>
        <router-link to="/habits" class="nav-link">Odatlar (Habits)</router-link>
        <router-link to="/notes" class="nav-link">Eslatmalar (Notes)</router-link>
        <router-link to="/search" class="nav-link">Qidiruv (Search)</router-link>
        <router-link to="/analytics" class="nav-link">Statistika (Analytics)</router-link>
      </div>

      <!-- Mobile hamburger toggle button -->
      <button class="mobile-nav-toggle" @click="mobileMenuOpen = !mobileMenuOpen" aria-label="Menu">
        <span class="hamburger-bar" :class="{ open: mobileMenuOpen }"></span>
        <span class="hamburger-bar" :class="{ open: mobileMenuOpen }"></span>
        <span class="hamburger-bar" :class="{ open: mobileMenuOpen }"></span>
      </button>
    </header>

    <!-- Mobile Hamburger Menu Overlay -->
    <div class="mobile-nav-overlay" :class="{ visible: mobileMenuOpen }" @click.self="mobileMenuOpen = false">
      <nav class="mobile-navigation">
        <router-link to="/" class="mobile-nav-link" @click="mobileMenuOpen = false">Boshqaruv (Dashboard)</router-link>
        <router-link to="/calendar" class="mobile-nav-link" @click="mobileMenuOpen = false">Taqvim (Calendar)</router-link>
        <router-link to="/habits" class="mobile-nav-link" @click="mobileMenuOpen = false">Odatlar (Habits)</router-link>
        <router-link to="/notes" class="mobile-nav-link" @click="mobileMenuOpen = false">Eslatmalar (Notes)</router-link>
        <router-link to="/ai-assistant" class="mobile-nav-link" @click="mobileMenuOpen = false">Yordamchi (AI Chat)</router-link>
        <router-link to="/search" class="mobile-nav-link" @click="mobileMenuOpen = false">Qidiruv (Search)</router-link>
        <router-link to="/analytics" class="mobile-nav-link" @click="mobileMenuOpen = false">Statistika (Analytics)</router-link>
      </nav>
    </div>

    <!-- Main Container -->
    <main class="ai-main-container">
      <div class="chat-workspace card-glass">
        <!-- Chat body -->
        <div class="chat-body" ref="chatBody">
          <div class="welcome-message" v-if="messages.length === 0">
            <span class="ai-icon">🤖</span>
            <h2>Salom! Men Sarhisob AI yordamchisiman.</h2>
            <p>Menga tabiiy tilda eslatma va vazifalar qo'shish haqida yozishingiz mumkin.</p>
            <div class="suggestions">
              <button
                v-for="sugg in suggestions"
                :key="sugg"
                class="suggestion-pill"
                @click="sendSuggestedMessage(sugg)"
              >
                {{ sugg }}
              </button>
            </div>
          </div>

          <div v-else class="messages-list">
            <div
              v-for="(msg, idx) in messages"
              :key="idx"
              class="message-bubble-wrapper"
              :class="msg.sender"
            >
              <div class="bubble">
                <div class="bubble-header-meta" v-if="msg.sender === 'assistant'">
                  <span class="assistant-label">🤖 AI Yordamchi</span>
                  <button class="btn-tts" @click="speakText(msg.text)" title="Ovozli o'qish">
                    🔊 Eshitish
                  </button>
                </div>

                <p class="bubble-text">{{ msg.text }}</p>
                <span class="bubble-time">{{ formatTime(msg.timestamp) }}</span>

                <!-- Confirmation Card nested inside relevant message -->
                <div
                  v-if="msg.pending_action && idx === messages.length - 1"
                  class="confirmation-card"
                >
                  <div class="confirm-details">
                    <span class="confirm-badge">Kutilmoqda: {{ getActionLabel(msg.pending_action.intent) }}</span>
                    <ul class="confirm-entities">
                      <li v-for="(val, key) in msg.pending_action.entities" :key="key">
                        <strong>{{ formatEntityKey(key) }}:</strong> {{ formatEntityValue(key, val) }}
                      </li>
                    </ul>
                  </div>
                  <div class="confirm-actions">
                    <button class="btn-confirm" @click="confirmAction(msg.pending_action)">
                      Tasdiqlash
                    </button>
                    <button class="btn-cancel" @click="cancelAction">
                      Bekor qilish
                    </button>
                  </div>
                </div>
              </div>
            </div>

            <!-- Loader -->
            <div v-if="loadingResponse" class="message-bubble-wrapper assistant">
              <div class="bubble processing">
                <span class="dot"></span>
                <span class="dot"></span>
                <span class="dot"></span>
              </div>
            </div>
          </div>
        </div>

        <!-- Input controller -->
        <div class="chat-footer">
          <!-- Speech Recording Button -->
          <button
            v-if="!isRecording"
            class="btn-mic"
            @click="startSpeechRecording"
            title="Ovozli buyruq yozish"
            :disabled="loadingResponse || pendingConfirmation"
          >
            🎙️
          </button>
          <button
            v-else
            class="btn-mic recording-pulse"
            @click="stopSpeechRecording"
            title="Yozishni to'xtatish"
          >
            🛑
          </button>

          <input
            type="text"
            v-model="inputMessage"
            placeholder="Buyruqni shu yerga yozing..."
            class="input-chat"
            @keyup.enter="sendMessage"
            :disabled="loadingResponse || pendingConfirmation || isRecording"
          />
          <button
            class="btn-send"
            @click="sendMessage"
            :disabled="!inputMessage.trim() || loadingResponse || pendingConfirmation || isRecording"
          >
            Yuborish
          </button>
        </div>
      </div>
    </main>
  </div>
</template>

<script>
import axios from 'axios';

export default {
  name: 'AIAssistantView',
  data() {
    return {
      mobileMenuOpen: false,
      conversationId: null,
      messages: [],
      inputMessage: '',
      loadingResponse: false,
      pendingConfirmation: false,

      // Audio STT
      isRecording: false,
      audioContext: null,
      audioStream: null,
      mediaStreamSource: null,
      processor: null,
      leftChannelSamples: [],
      sampleRate: null,

      suggestions: [
        "Ertaga soat 10 da dori ichishni eslat",
        "Sut sotib olish vazifasini yarat",
        "Bugungi kunlik rejamni ber",
        "Bob bilan uchrashuv eslatmasini yarat"
      ]
    };
  },
  methods: {
    getHeaders() {
      const token = localStorage.getItem('access_token') || localStorage.getItem('access');
      return token ? { Authorization: `Bearer ${token}` } : {};
    },
    async sendMessage() {
      if (!this.inputMessage.trim() || this.loadingResponse) return;

      const userMsgText = this.inputMessage;
      this.inputMessage = '';

      // Append user message locally
      this.messages.push({
        sender: 'user',
        text: userMsgText,
        timestamp: new Date()
      });

      this.scrollToBottom();
      this.loadingResponse = true;

      try {
        const headers = this.getHeaders();
        const res = await axios.post('/api/v1/ai/chat/', {
          message: userMsgText,
          conversation_id: this.conversationId
        }, { headers });

        this.conversationId = res.data.conversation_id;

        // Append response
        const newMsg = {
          sender: 'assistant',
          text: res.data.reply,
          timestamp: new Date()
        };

        if (res.data.requires_confirmation && res.data.pending_action) {
          newMsg.pending_action = res.data.pending_action;
          this.pendingConfirmation = true;
        }

        this.messages.push(newMsg);
      } catch (err) {
        console.error('AI chat error:', err);
        this.messages.push({
          sender: 'assistant',
          text: 'Ulanishda muammo yuz berdi. Iltimos, qaytadan urinib ko\'ring.',
          timestamp: new Date()
        });
      } finally {
        this.loadingResponse = false;
        this.scrollToBottom();
      }
    },
    sendSuggestedMessage(text) {
      this.inputMessage = text;
      this.sendMessage();
    },
    async confirmAction(action) {
      this.loadingResponse = true;
      this.pendingConfirmation = false;

      // Update pending action in message so it hides the buttons
      if (this.messages.length > 0) {
        this.messages[this.messages.length - 1].pending_action = null;
      }

      try {
        const headers = this.getHeaders();
        const res = await axios.post('/api/v1/ai/confirm/', {
          conversation_id: this.conversationId,
          intent: action.intent,
          entities: action.entities
        }, { headers });

        this.messages.push({
          sender: 'assistant',
          text: res.data.reply,
          timestamp: new Date()
        });
      } catch (err) {
        console.error('Confirmation error:', err);
        this.messages.push({
          sender: 'assistant',
          text: 'Amalni tasdiqlashda xato yuz berdi.',
          timestamp: new Date()
        });
      } finally {
        this.loadingResponse = false;
        this.scrollToBottom();
      }
    },
    cancelAction() {
      // Clear buttons
      if (this.messages.length > 0) {
        this.messages[this.messages.length - 1].pending_action = null;
      }
      this.pendingConfirmation = false;
      this.messages.push({
        sender: 'assistant',
        text: 'Amal bekor qilindi.',
        timestamp: new Date()
      });
      this.scrollToBottom();
    },

    // Voice STT/TTS calls
    async startSpeechRecording() {
      this.leftChannelSamples = [];
      try {
        const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
        this.audioStream = stream;

        const AudioContextClass = window.AudioContext || window.webkitAudioContext;
        this.audioContext = new AudioContextClass();
        this.sampleRate = this.audioContext.sampleRate;

        this.mediaStreamSource = this.audioContext.createMediaStreamSource(stream);
        this.processor = this.audioContext.createScriptProcessor(4096, 1, 1);

        const samplesList = [];
        this.processor.onaudioprocess = (e) => {
          const inputData = e.inputBuffer.getChannelData(0);
          samplesList.push(new Float32Array(inputData));
        };

        this.mediaStreamSource.connect(this.processor);
        this.processor.connect(this.audioContext.destination);

        this.leftChannelSamples = samplesList;
        this.isRecording = true;
      } catch (err) {
        alert('Mikrofon ruxsati berilmagan!');
        console.error('SpeechRecorder mic error:', err);
      }
    },
    async stopSpeechRecording() {
      if (this.isRecording) {
        this.isRecording = false;

        if (this.processor) {
          this.processor.disconnect();
          this.processor.onaudioprocess = null;
        }
        if (this.mediaStreamSource) {
          this.mediaStreamSource.disconnect();
        }
        if (this.audioContext) {
          this.audioContext.close();
        }
        if (this.audioStream) {
          this.audioStream.getTracks().forEach(track => track.stop());
        }

        const samples = this.mergeFloat32Arrays(this.leftChannelSamples);
        const wavBlob = this.encodeWav(samples, this.sampleRate || 44100);
        await this.uploadSpeechAudio(wavBlob);
      }
    },

    // Web Audio WAV encoder utility helper methods
    mergeFloat32Arrays(arrays) {
      let totalLength = 0;
      for (let i = 0; i < arrays.length; i++) {
        totalLength += arrays[i].length;
      }
      const result = new Float32Array(totalLength);
      let offset = 0;
      for (let i = 0; i < arrays.length; i++) {
        result.set(arrays[i], offset);
        offset += arrays[i].length;
      }
      return result;
    },
    encodeWav(samples, sampleRate) {
      const buffer = new ArrayBuffer(44 + samples.length * 2);
      const view = new DataView(buffer);

      this.writeString(view, 0, 'RIFF');
      view.setUint32(4, 36 + samples.length * 2, true);
      this.writeString(view, 8, 'WAVE');
      this.writeString(view, 12, 'fmt ');
      view.setUint32(16, 16, true);
      view.setUint16(20, 1, true);
      view.setUint16(22, 1, true);
      view.setUint32(24, sampleRate, true);
      view.setUint32(28, sampleRate * 2, true);
      view.setUint16(32, 2, true);
      view.setUint16(34, 16, true);
      this.writeString(view, 36, 'data');
      view.setUint32(40, samples.length * 2, true);

      this.floatTo16BitPCM(view, 44, samples);

      return new Blob([view], { type: 'audio/wav' });
    },
    writeString(view, offset, string) {
      for (let i = 0; i < string.length; i++) {
        view.setUint8(offset + i, string.charCodeAt(i));
      }
    },
    floatTo16BitPCM(output, offset, input) {
      for (let i = 0; i < input.length; i++, offset += 2) {
        let s = Math.max(-1, Math.min(1, input[i]));
        output.setInt16(offset, s < 0 ? s * 0x8000 : s * 0x7FFF, true);
      }
    },
    async uploadSpeechAudio(blob) {
      this.loadingResponse = true;
      try {
        const headers = this.getHeaders();
        headers['Content-Type'] = 'multipart/form-data';

        const formData = new FormData();
        formData.append('file', blob, 'user_speech.wav');

        const res = await axios.post('/api/v1/voice/transcribe/', formData, { headers });

        if (res.data.text) {
          this.inputMessage = res.data.text;
          await this.sendMessage();
        }
      } catch (err) {
        console.error('STT transcribe error:', err);
        this.messages.push({
          sender: 'assistant',
          text: 'Ovozli yozuvni aniqlashda muammo yuz berdi.',
          timestamp: new Date()
        });
      } finally {
        this.loadingResponse = false;
        this.scrollToBottom();
      }
    },
    async speakText(text) {
      try {
        const headers = this.getHeaders();
        const res = await axios.post('/api/v1/voice/synthesize/', { text }, {
          headers,
          responseType: 'blob'
        });

        const blobUrl = URL.createObjectURL(res.data);
        const audio = new Audio(blobUrl);
        await audio.play();
      } catch (err) {
        console.error('TTS synthesis synthesis failure:', err);
      }
    },

    // Formatting tools
    getActionLabel(intent) {
      const labels = {
        CREATE_TASK: "Vazifa yaratish",
        CREATE_REMINDER: "Eslatma yaratish",
        COMPLETE_TASK: "Vazifani bajarildi qilish",
        RESCHEDULE_TASK: "Vazifa muddatini o'zgartirish"
      };
      return labels[intent] || intent;
    },
    formatEntityKey(key) {
      const keys = {
        title: "Sarlavha",
        remind_at: "Eslatish vaqti",
        due_at: "Muddati",
        priority: "Muhimlik darajasi",
        task_id: "Vazifa ID"
      };
      return keys[key] || key;
    },
    formatEntityValue(key, val) {
      if (key === 'remind_at' || key === 'due_at') {
        const d = new Date(val);
        return d.toLocaleString('uz-UZ', {
          year: 'numeric',
          month: 'short',
          day: '2-digit',
          hour: '2-digit',
          minute: '2-digit'
        });
      }
      return val;
    },
    scrollToBottom() {
      this.$nextTick(() => {
        const el = this.$refs.chatBody;
        if (el) {
          el.scrollTop = el.scrollHeight;
        }
      });
    },
    formatTime(date) {
      const d = new Date(date);
      return d.toLocaleTimeString('uz-UZ', { hour: '2-digit', minute: '2-digit' });
    }
  }
};
</script>

<style scoped>
.ai-page-wrap {
  min-height: 90vh;
  margin: 1.5rem auto;
  max-width: 1200px;
  background: rgba(30, 41, 59, 0.4);
  border: 1px solid rgba(255, 255, 255, 0.05);
  border-radius: 20px;
  backdrop-filter: blur(12px);
  color: #f8fafc;
  overflow: hidden;
  display: flex;
  flex-direction: column;
}

/* Header style styling */
.ai-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 1.2rem 2.0rem;
  background: rgba(15, 23, 42, 0.5);
  border-bottom: 1.5px solid rgba(255, 255, 255, 0.08);
}
.logo-area {
  display: flex;
  align-items: center;
  gap: 0.75rem;
  cursor: pointer;
}
.logo {
  font-size: 1.8rem;
  font-weight: 700;
  background: linear-gradient(135deg, #38bdf8, #818cf8);
  -webkit-background-clip: text;
  background-clip: text;
  color: transparent;
}
.badge {
  background: rgba(56, 189, 248, 0.15);
  border: 1px solid rgba(56, 189, 248, 0.35);
  color: #38bdf8;
  padding: 0.2rem 0.6rem;
  border-radius: 9999px;
  font-size: 0.8rem;
  font-weight: 500;
}
.navigation-group {
  display: flex;
  gap: 0.8rem;
}
.nav-link {
  text-decoration: none;
  font-size: 0.95rem;
  color: #cbd5e1;
  font-weight: 600;
  padding: 0.5rem 1rem;
  border-radius: 8px;
  background: rgba(255,255,255,0.03);
  border: 1px solid rgba(255,255,255,0.06);
  transition: all 0.2s;
}
.nav-link:hover, .nav-link.router-link-active, .nav-link.router-link-exact-active {
  background: rgba(56, 189, 248, 0.1);
  color: #38bdf8;
  border-color: #38bdf8;
  box-shadow: 0 0 10px rgba(56, 189, 248, 0.1);
}

/* Main Container Workspace */
.ai-main-container {
  flex: 1;
  display: flex;
  justify-content: center;
  padding: 1.5rem 2.0rem;
  box-sizing: border-box;
}

.chat-workspace {
  width: 100%;
  max-width: 900px;
  height: calc(100vh - 160px);
  display: flex;
  flex-direction: column;
}

.card-glass {
  background: rgba(255, 255, 255, 0.03);
  backdrop-filter: blur(20px);
  border: 1px solid rgba(255, 255, 255, 0.06);
  border-radius: 20px;
  box-shadow: 0 8px 32px 0 rgba(0, 0, 0, 0.37);
}

/* Chat Body */
.chat-body {
  flex: 1;
  overflow-y: auto;
  padding: 2rem;
  display: flex;
  flex-direction: column;
  gap: 1.5rem;
}

/* Welcome UI details */
.welcome-message {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  height: 100%;
  text-align: center;
  color: #94a3b8;
}
.ai-icon {
  font-size: 4rem;
  margin-bottom: 1rem;
}
.welcome-message h2 {
  font-size: 1.6rem;
  font-weight: 700;
  color: #fff;
  margin: 0 0 0.5rem 0;
}
.welcome-message p {
  font-size: 1rem;
  max-width: 400px;
  line-height: 1.5;
  margin: 0 0 2rem 0;
}
.suggestions {
  display: flex;
  flex-direction: column;
  gap: 0.75rem;
  width: 100%;
  max-width: 420px;
}
.suggestion-pill {
  background: rgba(255, 255, 255, 0.04);
  border: 1px solid rgba(255, 255, 255, 0.08);
  border-radius: 12px;
  padding: 0.75rem 1rem;
  color: #cbd5e1;
  cursor: pointer;
  text-align: left;
  outline: none;
  font-size: 0.92rem;
  font-family: inherit;
  transition: all 0.25s ease;
}
.suggestion-pill:hover {
  background: rgba(99, 102, 241, 0.1);
  border-color: #6366f1;
  color: #fff;
  transform: translateY(-1px);
}

/* Message bubbles */
.messages-list {
  display: flex;
  flex-direction: column;
  gap: 1.5rem;
}
.message-bubble-wrapper {
  display: flex;
  width: 100%;
}
.message-bubble-wrapper.user {
  justify-content: flex-end;
}
.message-bubble-wrapper.assistant {
  justify-content: flex-start;
}
.bubble {
  max-width: 70%;
  padding: 1.25rem;
  border-radius: 16px;
  position: relative;
  box-shadow: 0 4px 15px rgba(0, 0, 0, 0.15);
}
.message-bubble-wrapper.user .bubble {
  background: linear-gradient(135deg, #4f46e5 0%, #6366f1 100%);
  color: #fff;
  border-bottom-right-radius: 4px;
}
.message-bubble-wrapper.assistant .bubble {
  background: rgba(255, 255, 255, 0.05);
  border: 1px solid rgba(255, 255, 255, 0.08);
  color: #f1f3f9;
  border-top-left-radius: 4px;
}

.bubble-header-meta {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 0.5rem;
  border-bottom: 1px solid rgba(255, 255, 255, 0.05);
  padding-bottom: 0.35rem;
  gap: 1.5rem;
}
.assistant-label {
  font-size: 0.8rem;
  font-weight: 600;
  color: #2dd4bf;
}
.btn-tts {
  background: rgba(255, 255, 255, 0.06);
  border: 1px solid rgba(255, 255, 255, 0.1);
  color: #cbd5e1;
  padding: 0.25rem 0.5rem;
  font-size: 0.78rem;
  border-radius: 4px;
  cursor: pointer;
  outline: none;
  font-family: inherit;
  transition: all 0.2s;
}
.btn-tts:hover {
  background: rgba(99, 102, 241, 0.2);
  border-color: #6366f1;
  color: white;
}

.bubble-text {
  font-size: 1rem;
  line-height: 1.5;
  margin: 0;
  white-space: pre-wrap;
}
.bubble-time {
  display: block;
  font-size: 0.75rem;
  color: rgba(255, 255, 255, 0.5);
  text-align: right;
  margin-top: 0.5rem;
}
.message-bubble-wrapper.assistant .bubble-time {
  color: #64748b;
}

/* Dots and loading animation */
.bubble.processing {
  display: flex;
  gap: 0.35rem;
  align-items: center;
  padding: 0.75rem 1.25rem;
  background: rgba(255, 255, 255, 0.03);
}
.dot {
  display: inline-block;
  width: 6px;
  height: 6px;
  border-radius: 50%;
  background: #94a3b8;
  animation: bounce 1.4s infinite ease-in-out both;
}
.dot:nth-child(1) { animation-delay: -0.32s; }
.dot:nth-child(2) { animation-delay: -0.16s; }
@keyframes bounce {
  0%, 80%, 100% { transform: scale(0); }
  40% { transform: scale(1.0); }
}

/* Confirmation card styling */
.confirmation-card {
  margin-top: 1rem;
  background: rgba(0, 0, 0, 0.25);
  border: 1px solid rgba(239, 68, 68, 0.25);
  border-radius: 8px;
  padding: 1rem;
  display: flex;
  flex-direction: column;
  gap: 0.75rem;
}
.confirm-badge {
  background: rgba(239, 68, 68, 0.15);
  color: #fca5a5;
  font-size: 0.75rem;
  font-weight: 600;
  padding: 0.25rem 0.5rem;
  border-radius: 4px;
  border: 1px solid rgba(239, 68, 68, 0.3);
  display: inline-block;
  margin-bottom: 0.5rem;
}
.confirm-entities {
  list-style: none;
  padding: 0;
  margin: 0;
  display: flex;
  flex-direction: column;
  gap: 0.35rem;
}
.confirm-entities li {
  font-size: 0.85rem;
  color: #cbd5e1;
}
.confirm-actions {
  display: flex;
  gap: 0.75rem;
}
.btn-confirm {
  background: #ef4444;
  color: white;
  border: none;
  font-size: 0.85rem;
  font-weight: 600;
  padding: 0.5rem 1rem;
  border-radius: 6px;
  cursor: pointer;
  transition: background-color 0.2s;
}
.btn-confirm:hover {
  background: #dc2626;
}
.btn-cancel {
  background: transparent;
  border: 1px solid rgba(255, 255, 255, 0.15);
  color: #cbd5e1;
  font-size: 0.85rem;
  font-weight: 500;
  padding: 0.5rem 1rem;
  border-radius: 6px;
  cursor: pointer;
  transition: all 0.2s;
}
.btn-cancel:hover {
  background: rgba(255, 255, 255, 0.05);
  border-color: rgba(255, 255, 255, 0.3);
}

/* Chat Input Area */
.chat-footer {
  padding: 1.5rem 2rem;
  background: rgba(0, 0, 0, 0.15);
  border-top: 1px solid rgba(255, 255, 255, 0.05);
  display: flex;
  gap: 1rem;
  border-bottom-left-radius: 20px;
  border-bottom-right-radius: 20px;
  align-items: center;
}
.input-chat {
  flex: 1;
  background: rgba(0, 0, 0, 0.25);
  border: 1px solid rgba(255, 255, 255, 0.1);
  border-radius: 12px;
  padding: 1rem;
  color: #f1f3f9;
  font-size: 1rem;
  outline: none;
  transition: all 0.3s ease;
}
.input-chat:focus {
  border-color: #6366f1;
  box-shadow: 0 0 10px rgba(99, 102, 241, 0.15);
}
.input-chat:disabled {
  background: rgba(255, 255, 255, 0.01);
  color: #64748b;
  cursor: not-allowed;
}
.btn-send {
  background: linear-gradient(135deg, #2dd4bf 0%, #6366f1 100%);
  color: #fff;
  border: none;
  padding: 1rem 1.75rem;
  border-radius: 12px;
  font-weight: 600;
  cursor: pointer;
  transition: all 0.3s;
}
.btn-send:hover:not(:disabled) {
  transform: translateY(-1px);
  box-shadow: 0 4px 15px rgba(99, 102, 241, 0.3);
}
.btn-send:disabled {
  background: #334155;
  color: #64748b;
  cursor: not-allowed;
  transform: none;
  box-shadow: none;
}

/* Mic controls with warning frames animation */
.btn-mic {
  background: rgba(255, 255, 255, 0.04);
  border: 1px solid rgba(255, 255, 255, 0.1);
  color: white;
  width: 48px;
  height: 48px;
  border-radius: 50%;
  font-size: 1.25rem;
  cursor: pointer;
  display: flex;
  align-items: center;
  justify-content: center;
  transition: all 0.25s;
}
.btn-mic:hover:not(:disabled) {
  border-color: #6366f1;
  background: rgba(99, 102, 241, 0.1);
}
.btn-mic:disabled {
  background: transparent;
  border-color: rgba(255, 255, 255, 0.03);
  color: #64748b;
  cursor: not-allowed;
}
.btn-mic.recording-pulse {
  background: #ef4444 !important;
  color: white !important;
  border-color: #ef4444 !important;
  animation: mic-pulse 1.2s infinite;
}
@keyframes mic-pulse {
  0% { transform: scale(1); box-shadow: 0 0 0 0 rgba(239, 68, 68, 0.5); }
  70% { transform: scale(1.05); box-shadow: 0 0 0 10px rgba(239, 68, 68, 0); }
  100% { transform: scale(1); box-shadow: 0 0 0 0 rgba(239, 68, 68, 0); }
}

/* Mobile Navigation Hamburger button */
.mobile-nav-toggle {
  display: none;
  flex-direction: column;
  justify-content: space-between;
  width: 24px;
  height: 18px;
  background: transparent;
  border: none;
  cursor: pointer;
  padding: 0;
  z-index: 110;
}
.hamburger-bar {
  width: 100%;
  height: 2px;
  background-color: #cbd5e1;
  border-radius: 2px;
  transition: all 0.3s ease;
}
.hamburger-bar.open:nth-child(1) {
  transform: translateY(8px) rotate(45deg);
}
.hamburger-bar.open:nth-child(2) {
  opacity: 0;
}
.hamburger-bar.open:nth-child(3) {
  transform: translateY(-8px) rotate(-45deg);
}

/* Mobile overlay drawer style */
.mobile-nav-overlay {
  position: fixed;
  top: 0;
  left: 0;
  width: 100vw;
  height: 100dvh;
  background: rgba(15, 23, 42, 0.95);
  backdrop-filter: blur(20px);
  z-index: 100;
  display: flex;
  justify-content: center;
  align-items: center;
  opacity: 0;
  pointer-events: none;
  transition: opacity 0.3s ease;
}
.mobile-nav-overlay.visible {
  opacity: 1;
  pointer-events: auto;
}
.mobile-navigation {
  display: flex;
  flex-direction: column;
  gap: 1.5rem;
  align-items: center;
  width: 80%;
  max-width: 320px;
}
.mobile-nav-link {
  text-decoration: none;
  font-size: 1.25rem;
  font-weight: 600;
  color: #cbd5e1;
  padding: 1rem 2rem;
  width: 100%;
  text-align: center;
  border-radius: 12px;
  background: rgba(255, 255, 255, 0.02);
  border: 1px solid rgba(255, 255, 255, 0.05);
  transition: all 0.2s ease;
}
.mobile-nav-link:hover, .mobile-nav-link.router-link-active, .mobile-nav-link.router-link-exact-active {
  color: #38bdf8;
  border-color: rgba(56, 189, 248, 0.3);
  background: rgba(56, 189, 248, 0.08);
  box-shadow: 0 0 15px rgba(56, 189, 248, 0.1);
  transform: translateY(-2px);
}

/* Responsive Styles */
@media (max-width: 1024px) {
  .ai-page-wrap {
    margin: 1rem;
    max-width: 100%;
  }
}

@media (max-width: 900px) {
  .ai-header {
    padding: 1.2rem 1.5rem;
  }
  .navigation-group {
    display: none;
  }
  .mobile-nav-toggle {
    display: flex;
  }
  .ai-page-wrap {
    margin: 0 !important;
    min-height: 100dvh;
    border-radius: 0 !important;
    border: none;
  }
}

@media (max-width: 768px) {
  .ai-main-container {
    padding: 0.75rem !important;
  }
  .chat-workspace {
    border-radius: 12px !important;
  }
  .chat-body {
    padding: 1rem !important;
    height: calc(100dvh - 220px) !important;
  }
  .chat-footer {
    padding: 0.75rem !important;
    gap: 0.5rem !important;
  }
  .input-chat {
    padding: 0.75rem !important;
    font-size: 0.95rem !important;
  }
  .btn-send {
    padding: 0.75rem 1.25rem !important;
  }
}
</style>
