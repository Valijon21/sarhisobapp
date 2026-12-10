<template>
  <div class="ai-assistant-view app-page-body" data-accent="pink">
    <!-- AI Web Container -->
    <div class="ai-container">
      <div class="chat-workspace card-glass">
        <!-- Sidebar for past conversations -->
        <div class="chat-sidebar">
          <button
            class="btn-new-chat"
            @click="startNewConversation"
          >
            <span>+ Yangi suhbat</span>
          </button>
          
          <div class="conversations-list">
            <div
              v-for="conv in conversations"
              :key="conv.id"
              class="conversation-item"
              :class="{ active: currentConversationId === conv.id }"
              @click="selectConversation(conv.id)"
            >
              <span class="chat-icon">💬</span>
              <span class="chat-title">{{ conv.title }}</span>
              <button 
                class="btn-delete-conv" 
                title="Suhbatni o'chirish"
                @click.stop="deleteConversation(conv.id)"
              >
                🗑️
              </button>
            </div>
          </div>
        </div>

        <!-- Main Chat Area -->
        <div class="chat-main">
          <!-- Chat body -->
          <div
            ref="chatBody"
            class="chat-body"
          >
            <div
              v-if="messages.length === 0"
              class="welcome-message"
            >
              <span class="ai-icon">🤖</span>
              <h2>Salom! Men Sarhisob AI yordamchisiman.</h2>
              <p class="welcome-desc">Menga tabiiy tilda eslatma va vazifalar qo'shish haqida yozishingiz mumkin.</p>
              
              <!-- Primary Onboarding Voice CTA -->
              <button
                class="btn btn-primary btn-lg welcome-cta"
                @click="startSpeechRecording"
              >
                🎙️ Ovozli buyruq yuborish
              </button>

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

            <div
              v-else
              class="messages-list"
            >
              <div
                v-for="(msg, idx) in messages"
                :key="idx"
                class="message-bubble-wrapper"
                :class="msg.sender"
              >
                <div class="bubble">
                  <div
                    v-if="msg.sender === 'assistant'"
                    class="bubble-header-meta"
                  >
                    <span class="assistant-label">🤖 AI Yordamchi</span>
                    <button
                      class="btn-tts"
                      title="Ovozli o'qish"
                      @click="speakText(msg.text)"
                    >
                      🔊 Eshitish
                    </button>
                  </div>

                  <p class="bubble-text">
                    {{ msg.text }}
                  </p>
                  <span class="bubble-time">{{ formatTime(msg.timestamp) }}</span>

                  <!-- Confirmation Card nested inside relevant message -->
                  <div
                    v-if="msg.pending_action && idx === messages.length - 1"
                    class="confirmation-card"
                  >
                    <div class="confirm-details">
                      <span class="confirm-badge">Kutilmoqda: {{ getActionLabel(msg.pending_action.intent) }}</span>
                      <ul class="confirm-entities">
                        <li
                          v-for="(val, key) in msg.pending_action.entities"
                          :key="key"
                        >
                          <strong>{{ formatEntityKey(key) }}:</strong> {{ formatEntityValue(key, val) }}
                        </li>
                      </ul>
                    </div>
                    <div class="confirm-actions">
                      <button
                        class="btn-confirm"
                        @click="confirmAction(msg.pending_action)"
                      >
                        Tasdiqlash
                      </button>
                      <button
                        class="btn-cancel"
                        @click="cancelAction"
                      >
                        Bekor qilish
                      </button>
                    </div>
                  </div>
                </div>
              </div>

              <!-- Loader -->
              <div
                v-if="loadingResponse"
                class="message-bubble-wrapper assistant"
              >
                <div class="bubble processing">
                  <span class="dot" />
                  <span class="dot" />
                  <span class="dot" />
                </div>
              </div>
            </div>
          </div>

          <!-- Mic device selector -->
          <div
            v-if="audioDevices.length > 1"
            class="mic-device-selector"
          >
            <label for="mic-select">🎙️ Mikrofon:</label>
            <select
              id="mic-select"
              v-model="selectedAudioDeviceId"
              class="mic-select"
            >
              <option
                v-for="device in audioDevices"
                :key="device.deviceId"
                :value="device.deviceId"
              >
                {{ device.label || 'Mikrofon ' + device.deviceId.slice(0, 8) }}
              </option>
            </select>
          </div>

          <!-- Quick action shortcuts -->
          <div class="chat-quick-actions">
            <button
              v-for="(qa, idx) in quickActions"
              :key="idx"
              class="btn-qa-pill"
              :disabled="loadingResponse || pendingConfirmation"
              @click="triggerQuickAction(qa.query)"
            >
              <span class="qa-icon">{{ qa.icon }}</span> {{ qa.label }}
            </button>
          </div>

          <!-- Input controller -->
          <div class="chat-footer">
            <!-- Speech Recording Button -->
            <button
              v-if="!isRecording"
              class="btn-mic"
              title="Ovozli buyruq yozish"
              :disabled="loadingResponse || pendingConfirmation"
              @click="startSpeechRecording"
            >
              🎙️
            </button>
            <button
              v-else
              class="btn-mic recording-pulse"
              title="Yozishni to'xtatish"
              @click="stopSpeechRecording"
            >
              🛑
            </button>

            <div
              v-if="isRecording"
              class="audio-wave-visualizer"
            >
              <div
                v-for="i in 16"
                :key="i"
                class="wave-bar"
                :style="{
                  transform: `scaleY(${0.15 + (audioLevel / 255) * (0.85 + Math.abs(Math.sin(i * 0.4 + audioLevel * 0.12)) * 1.8)})`,
                  opacity: 0.3 + (audioLevel / 255) * 0.7
                }"
              />
            </div>
            <input
              v-else
              v-model="inputMessage"
              type="text"
              placeholder="Buyruqni shu yerga yozing..."
              class="input-chat"
              :disabled="loadingResponse || pendingConfirmation"
              @keyup.enter="sendMessage"
            >
            <button
              class="btn-send"
              :disabled="!inputMessage.trim() || loadingResponse || pendingConfirmation || isRecording"
              @click="sendMessage"
            >
              Yuborish
            </button>
          </div>
        </div>
      </div>
      <Teleport to="body">
        <div
          v-if="showDeleteConfirm"
          class="custom-modal-overlay"
          @click="cancelDelete"
        >
          <div
            class="custom-modal-card"
            @click.stop
          >
            <div class="custom-modal-icon">
              🗑️
            </div>

            <h3 class="custom-modal-title">
              Suhbatning o'chirilishi
            </h3>

            <p class="custom-modal-text">
              Ushbu suhbat tarixini rostdan ham o'chirishni xohlaysizmi? Bu amalni qaytarib bo'lmaydi.
            </p>

            <div class="custom-modal-actions">
              <button
                type="button"
                class="btn btn-secondary"
                @click="cancelDelete"
              >
                Bekor qilish
              </button>

              <button
                type="button"
                class="btn btn-danger"
                @click="confirmDeleteConversation"
              >
                Ha, o'chirish
              </button>
            </div>
          </div>
        </div>
      </Teleport>
    </div>
  </div>
</template>

<script>
import axios from 'axios'
import { useToast } from '../composables/useToast'

export default {
  name: 'AIAssistantView',
  data() {
    return {
      currentConversationId: null,
      conversations: [],
      messages: [],
      inputMessage: '',
      loadingResponse: false,
      pendingConfirmation: false,

      // Audio STT
      isRecording: false,
      mediaRecorder: null,
      audioChunks: [],
      audioLevel: 0,
      audioContext: null,
      audioSource: null,
      analyser: null,
      animationFrameId: null,
      audioDevices: [],
      selectedAudioDeviceId: '',
      wasVoiceInput: false,
      currentAudio: null,

      suggestions: [
        'Ertaga soat 10 da dori ichishni eslat',
        'Sut sotib olish vazifasini yarat',
        'Bugungi kunlik rejamni ber',
        'Bob bilan uchrashuv eslatmasini yarat'
      ],

      quickActions: [
        { label: 'Bugungi reja', icon: '📋', query: 'Bugungi rejalarim nima?' },
        { label: 'Vazifalarim', icon: '✅', query: 'Vazifalarim bormi?' },
        { label: 'Eslatmalar', icon: '🔔', query: 'Eslatmalarim bormi?' },
        { label: 'Kunlik odatlar', icon: '🌱', query: 'Bugungi odatlarim nima?' }
      ],
      showDeleteConfirm: false,
      conversationIdToDelete: null
    }
  },
  created() {
    this.loadConversations()
    this.enumerateAudioDevices()
  },
  beforeUnmount() {
    this.stopCurrentAudio()
  },
  methods: {
    async enumerateAudioDevices() {
      try {
        // Request mic permission first so labels are populated
        const tempStream = await navigator.mediaDevices.getUserMedia({ audio: true })
        tempStream.getTracks().forEach(t => t.stop())

        const devices = await navigator.mediaDevices.enumerateDevices()
        this.audioDevices = devices.filter(d => d.kind === 'audioinput')

        // Auto-select a real mic — skip virtual devices (Voicemod, VB-Audio, etc.)
        const realMic = this.audioDevices.find(
          d => !/(voicemod|virtual|vb-audio)/i.test(d.label)
        )
        if (realMic) {
          this.selectedAudioDeviceId = realMic.deviceId
        } else if (this.audioDevices.length > 0) {
          this.selectedAudioDeviceId = this.audioDevices[0].deviceId
        }
        console.log('Available audio devices:', this.audioDevices.map(d => d.label))
        console.log('Auto-selected mic:', this.selectedAudioDeviceId)
      } catch (err) {
        console.warn('Could not enumerate audio devices:', err)
      }
    },
    async loadConversations() {
      try {
        const res = await axios.get('/api/v1/ai/conversations/')
        this.conversations = res.data
        if (this.conversations.length > 0 && !this.currentConversationId) {
          await this.selectConversation(this.conversations[0].id)
        }
      } catch (err) {
        console.error('Failed to load conversations:', err)
      }
    },
    async selectConversation(id) {
      this.stopCurrentAudio()
      this.currentConversationId = id
      this.loadingResponse = true
      this.pendingConfirmation = false
      try {
        const res = await axios.get(`/api/v1/ai/conversations/${id}/`)
        this.messages = res.data.map(m => ({
          sender: m.sender,
          text: m.text,
          timestamp: new Date(m.created_at)
        }))
        this.scrollToBottom()
      } catch (err) {
        console.error('Failed to load conversation messages:', err)
        useToast().error('Suhbat xabarlarini yuklashda xatolik yuz berdi.')
      } finally {
        this.loadingResponse = false
      }
    },
    async startNewConversation() {
      this.stopCurrentAudio()
      try {
        const res = await axios.post('/api/v1/ai/conversations/')
        const newConv = res.data
        this.conversations.unshift(newConv)
        this.currentConversationId = newConv.id
        this.messages = []
        this.pendingConfirmation = false
      } catch (err) {
        console.error('Failed to start new conversation:', err)
        useToast().error('Yangi suhbat boshlashda xatolik yuz berdi.')
      }
    },
    deleteConversation(id) {
      this.conversationIdToDelete = id
      this.showDeleteConfirm = true
    },
    cancelDelete() {
      this.showDeleteConfirm = false
      this.conversationIdToDelete = null
    },
    async confirmDeleteConversation() {
      if (!this.conversationIdToDelete) return
      const id = this.conversationIdToDelete
      try {
        await axios.delete(`/api/v1/ai/conversations/${id}/`)
        this.conversations = this.conversations.filter(c => c.id !== id)
        if (this.currentConversationId === id) {
          if (this.conversations.length > 0) {
            await this.selectConversation(this.conversations[0].id)
          } else {
            this.currentConversationId = null
            this.messages = []
          }
        }
        useToast().success('Suhbat muvaffaqiyatli o\'chirildi.')
      } catch (err) {
        console.error('Failed to delete conversation:', err)
        useToast().error('Suhbatni o\'chirishda xatolik yuz berdi.')
      } finally {
        this.cancelDelete()
      }
    },
    async refreshConversationsList() {
      try {
        const res = await axios.get('/api/v1/ai/conversations/')
        this.conversations = res.data
      } catch (err) {
        console.error('Failed to refresh conversations:', err)
      }
    },
    async sendMessage() {
      if (!this.inputMessage.trim() || this.loadingResponse) return

      const userMsgText = this.inputMessage
      this.inputMessage = ''

      this.messages.push({
        sender: 'user',
        text: userMsgText,
        timestamp: new Date()
      })

      this.scrollToBottom()
      this.loadingResponse = true

      try {
        const res = await axios.post('/api/v1/ai/chat/', {
          message: userMsgText,
          conversation_id: this.currentConversationId
        })

        this.currentConversationId = res.data.conversation_id

        const newMsg = {
          sender: 'assistant',
          text: res.data.reply,
          timestamp: new Date()
        }

        if (res.data.requires_confirmation && res.data.pending_action) {
          newMsg.pending_action = res.data.pending_action
          this.pendingConfirmation = true
        }

        this.messages.push(newMsg)
        await this.refreshConversationsList()

        if (res.data.auto_speak || this.wasVoiceInput) {
          this.speakText(res.data.reply)
        }
      } catch (err) {
        console.error('AI chat error:', err)
        this.messages.push({
          sender: 'assistant',
          text: 'Ulanishda muammo yuz berdi. Iltimos, qaytadan urinib ko\'ring.',
          timestamp: new Date()
        })
      } finally {
        this.wasVoiceInput = false
        this.loadingResponse = false
        this.scrollToBottom()
      }
    },
    sendSuggestedMessage(text) {
      this.inputMessage = text
      this.sendMessage()
    },
    async confirmAction(action) {
      if (this.loadingResponse) return
      this.loadingResponse = true
      const message = this.messages[this.messages.length - 1]
      const conversationId = this.currentConversationId

      try {
        const res = await axios.post('/api/v1/ai/confirm/', {
          conversation_id: conversationId,
          proposal_id: action.id
        })

        if (this.currentConversationId !== conversationId) return
        if (message) message.pending_action = null
        this.pendingConfirmation = false
        this.messages.push({
          sender: 'assistant',
          text: res.data.reply,
          timestamp: new Date()
        })
      } catch (err) {
        console.error('Confirmation error:', err)
        if (this.currentConversationId !== conversationId) return
        if ([400, 404, 410].includes(err.response?.status)) {
          if (message) message.pending_action = null
          this.pendingConfirmation = false
        }
        useToast().error('Amalni tasdiqlashda xato yuz berdi.')
      } finally {
        this.loadingResponse = false
        this.scrollToBottom()
      }
    },
    cancelAction() {
      if (this.messages.length > 0) {
        this.messages[this.messages.length - 1].pending_action = null
      }
      this.pendingConfirmation = false
      this.messages.push({
        sender: 'assistant',
        text: 'Amal bekor qilindi.',
        timestamp: new Date()
      })
      this.scrollToBottom()
    },
    async startSpeechRecording() {
      this.stopCurrentAudio()
      this.audioChunks = []
      try {
        const audioConstraints = {
          echoCancellation: true,
          noiseSuppression: true,
          autoGainControl: true
        }
        if (this.selectedAudioDeviceId) {
          audioConstraints.deviceId = { exact: this.selectedAudioDeviceId }
        }
        const stream = await navigator.mediaDevices.getUserMedia({ audio: audioConstraints })

        // Mic track diagnostics
        const tracks = stream.getAudioTracks()
        console.log('--- MIC DIAGNOSTICS ---')
        console.log('Audio tracks count:', tracks.length)
        for (const t of tracks) {
          console.log('Track label:', t.label)
          console.log('Track enabled:', t.enabled)
          console.log('Track muted:', t.muted)
          console.log('Track readyState:', t.readyState)
          console.log('Track settings:', JSON.stringify(t.getSettings()))
        }

        const AudioContextClass = window.AudioContext || window.webkitAudioContext
        this.audioContext = new AudioContextClass()
        
        // Explicitly resume Context in user-triggered event thread
        await this.audioContext.resume()
        console.log('AudioContext state:', this.audioContext.state, 'sampleRate:', this.audioContext.sampleRate)
        
        this.audioSource = this.audioContext.createMediaStreamSource(stream)
        this.analyser = this.audioContext.createAnalyser()
        this.analyser.fftSize = 256
        this.analyser.minDecibels = -100
        this.analyser.maxDecibels = -10
        this.analyser.smoothingTimeConstant = 0.3
        this.audioSource.connect(this.analyser)

        const supportedTypes = [
          'audio/webm;codecs=opus',
          'audio/webm',
          'audio/ogg;codecs=opus',
          'audio/ogg',
          'audio/mp4',
          'audio/aac'
        ]

        let selectedMime = ''
        for (const type of supportedTypes) {
          if (MediaRecorder.isTypeSupported(type)) {
            selectedMime = type
            break
          }
        }

        const options = selectedMime ? { mimeType: selectedMime } : {}
        this.mediaRecorder = new MediaRecorder(stream, options)

        this.mediaRecorder.ondataavailable = (event) => {
          if (event.data.size > 0) {
            this.audioChunks.push(event.data)
          }
        }

        this.mediaRecorder.onstop = async () => {
          const actualMime = this.mediaRecorder.mimeType || 'audio/webm'
          const recordingBlob = new Blob(this.audioChunks, { type: actualMime })
          
          stream.getTracks().forEach(track => track.stop())
          
          console.log('Recording blob size:', recordingBlob.size, 'type:', recordingBlob.type)
          await this.uploadSpeechAudio(recordingBlob)
        }

        this.mediaRecorder.start(1000)
        this.isRecording = true
        this.audioLevel = 0
        this._diagCounter = 0
        this.animateVisualizer()
      } catch (err) {
        useToast().error('Mikrofon ruxsati berilmagan!')
        console.error('MediaRecorder start error:', err)
      }
    },
    animateVisualizer() {
      if (!this.isRecording || !this.analyser) {
        this.audioLevel = 0
        return
      }
      const bufferLength = this.analyser.frequencyBinCount
      const dataArray = new Uint8Array(bufferLength)
      
      // Use time-domain data: silence=128, sound deviates from 128
      this.analyser.getByteTimeDomainData(dataArray)

      let maxDeviation = 0
      for (let i = 0; i < bufferLength; i++) {
        const deviation = Math.abs(dataArray[i] - 128)
        if (deviation > maxDeviation) maxDeviation = deviation
      }
      
      // Scale deviation (0-128) to match audioLevel range (0-255)
      this.audioLevel = Math.min(255, maxDeviation * 2)

      // Log diagnostics every ~60 frames (~1s) to avoid console flood
      this._diagCounter = (this._diagCounter || 0) + 1
      if (this._diagCounter % 60 === 1) {
        console.log('Voice level:', this.audioLevel, 'maxDeviation:', maxDeviation, 'raw sample[0-5]:', Array.from(dataArray.slice(0, 6)))
      }

      this.animationFrameId = requestAnimationFrame(this.animateVisualizer)
    },
    stopSpeechRecording() {
      if (this.mediaRecorder && this.isRecording) {
        this.mediaRecorder.stop()
        this.isRecording = false
      }
      if (this.animationFrameId) {
        cancelAnimationFrame(this.animationFrameId)
        this.animationFrameId = null
      }
      if (this.audioSource) {
        this.audioSource.disconnect()
        this.audioSource = null
      }
      if (this.audioContext) {
        this.audioContext.close()
        this.audioContext = null
      }
      this.analyser = null
      this.audioLevel = 0
    },
    async uploadSpeechAudio(blob) {
      this.loadingResponse = true
      try {
        const formData = new FormData()
        const actualMime = blob.type || 'audio/webm'
        let fileExt = 'webm'
        if (actualMime.includes('ogg')) fileExt = 'ogg'
        else if (actualMime.includes('mp4')) fileExt = 'mp4'
        else if (actualMime.includes('wav')) fileExt = 'wav'
        else if (actualMime.includes('aac')) fileExt = 'aac'

        formData.append('file', blob, `user_speech.${fileExt}`)

        const res = await axios.post('/api/v1/voice/transcribe/', formData, {
          headers: { 'Content-Type': 'multipart/form-data' }
        })

        if (res.data.text) {
          this.inputMessage = res.data.text
          this.wasVoiceInput = true
          await this.sendMessage()
        }
      } catch (err) {
        console.error('STT transcribe error:', err)
        this.messages.push({
          sender: 'assistant',
          text: 'Ovozli yozuvni aniqlashda muammo yuz berdi.',
          timestamp: new Date()
        })
      } finally {
        this.loadingResponse = false
        this.scrollToBottom()
      }
    },
    async speakText(text) {
      const toast = useToast()
      try {
        this.stopCurrentAudio()

        const res = await axios.post('/api/v1/voice/synthesize/', { text }, {
          responseType: 'blob'
        })

        const blobUrl = URL.createObjectURL(res.data)
        const audio = new Audio(blobUrl)
        this.currentAudio = audio

        const cleanup = () => {
          URL.revokeObjectURL(blobUrl)
          audio.removeEventListener('ended', cleanup)
          audio.removeEventListener('error', cleanup)
          if (this.currentAudio === audio) {
            this.currentAudio = null
          }
        }

        audio.addEventListener('ended', cleanup)
        audio.addEventListener('error', cleanup)

        await audio.play()
      } catch (err) {
        console.error('TTS synthesis failure:', err)
        toast.error('Ovozli o\'qishda xatolik yuz berdi.')
      }
    },
    stopCurrentAudio() {
      if (this.currentAudio) {
        try {
          this.currentAudio.pause()
        } catch (e) {
          console.error('Failed to pause audio:', e)
        }
        this.currentAudio = null
      }
    },
    triggerQuickAction(query) {
      if (this.loadingResponse || this.pendingConfirmation) return
      this.inputMessage = query
      this.wasVoiceInput = true
      this.sendMessage()
    },
    getActionLabel(intent) {
      const labels = {
        CREATE_TASK: 'Vazifa yaratish',
        CREATE_REMINDER: 'Eslatma yaratish',
        COMPLETE_TASK: 'Vazifani bajarildi qilish',
        RESCHEDULE_TASK: 'Vazifa muddatini o\'zgartirish'
      }
      return labels[intent] || intent
    },
    formatEntityKey(key) {
      const keys = {
        title: 'Sarlavha',
        remind_at: 'Eslatish vaqti',
        due_at: 'Muddati',
        priority: 'Muhimlik darajasi',
        task_id: 'Vazifa ID'
      }
      return keys[key] || key
    },
    formatEntityValue(key, val) {
      if (!val) return 'Kiritilmagan'
      if (key === 'remind_at' || key === 'due_at') {
        const d = new Date(val)
        if (isNaN(d.getTime())) return val
        return d.toLocaleString('uz-UZ', {
          year: 'numeric',
          month: 'short',
          day: '2-digit',
          hour: '2-digit',
          minute: '2-digit'
        })
      }
      return val
    },
    scrollToBottom() {
      this.$nextTick(() => {
        const el = this.$refs.chatBody
        if (el) {
          el.scrollTop = el.scrollHeight
        }
      })
    },
    formatTime(date) {
      const d = new Date(date)
      return d.toLocaleTimeString('uz-UZ', { hour: '2-digit', minute: '2-digit' })
    }
  }
}
</script>

<style scoped>
/* Main Container Workspace */
.ai-assistant-view {
  display: flex;
  justify-content: center;
}

.chat-workspace {
  width: 100%;
  height: calc(100vh - 160px);
  display: flex;
  flex-direction: row;
  overflow: hidden;
  box-shadow: 0 20px 25px -5px rgba(0, 0, 0, 0.4), 0 8px 10px -6px rgba(0, 0, 0, 0.4);
}

.card-glass {
  background: rgba(255, 255, 255, 0.02);
  backdrop-filter: blur(20px);
  border: 1px solid rgba(255, 255, 255, 0.04);
  border-radius: 20px;
}

/* Sidebar Styling */
.chat-sidebar {
  width: 260px;
  min-width: 260px;
  background: rgba(0, 0, 0, 0.2);
  border-right: 1px solid rgba(255, 255, 255, 0.08);
  display: flex;
  flex-direction: column;
  padding: 1.25rem;
  gap: 1.25rem;
}

.btn-new-chat {
  background: rgba(255, 255, 255, 0.04);
  border: 1px dashed rgba(255, 255, 255, 0.15);
  color: #fff;
  border-radius: 12px;
  padding: 0.75rem;
  font-weight: 600;
  cursor: pointer;
  width: 100%;
  text-align: center;
  transition: background-color 0.2s ease, border-color 0.2s ease;
  font-family: inherit;
}

.btn-new-chat:hover {
  background: var(--color-accent-glow);
  border-color: var(--color-accent);
}

.conversations-list {
  flex: 1;
  overflow-y: auto;
  display: flex;
  flex-direction: column;
  gap: 0.5rem;
  padding-right: 0.25rem;
}

.conversations-list::-webkit-scrollbar {
  width: 4px;
}

.conversations-list::-webkit-scrollbar-thumb {
  background: rgba(255, 255, 255, 0.1);
  border-radius: 4px;
}

.conversation-item {
  display: flex;
  align-items: center;
  gap: 0.75rem;
  padding: 0.75rem 1rem;
  border-radius: 10px;
  cursor: pointer;
  transition: background-color 0.2s ease, color 0.2s ease;
  color: #cbd5e1;
  font-weight: 400;
  font-size: 0.9rem;
  position: relative;
}

.conversation-item:hover, .conversation-item.active {
  background: rgba(255, 255, 255, 0.03);
  color: #fff;
}

.conversation-item.active {
  background: var(--color-accent-glow) !important;
  border-left: 3px solid var(--color-accent);
  font-weight: 600;
}

.chat-icon {
  font-size: 1rem;
}

.chat-title {
  flex: 1;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
  padding-right: 1.5rem;
}

.btn-delete-conv {
  position: absolute;
  right: 0.5rem;
  background: transparent;
  border: none;
  cursor: pointer;
  font-size: 0.85rem;
  opacity: 0;
  transition: opacity 0.2s ease;
  padding: 0.25rem;
}

.conversation-item:hover .btn-delete-conv {
  opacity: 1;
}

/* Chat Main (Right Side) */
.chat-main {
  flex: 1;
  display: flex;
  flex-direction: column;
  overflow: hidden;
  height: 100%;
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

.chat-body::-webkit-scrollbar {
  width: 6px;
}

.chat-body::-webkit-scrollbar-thumb {
  background: rgba(255, 255, 255, 0.08);
  border-radius: 6px;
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
  padding: 1.5rem;
}

.ai-icon {
  font-size: 4rem;
  margin-bottom: 1rem;
}

.welcome-message h2 {
  font-size: clamp(1.4rem, 2vw + 0.8rem, 1.8rem);
  font-weight: 700;
  color: #fff;
  margin: 0 0 0.75rem 0;
}

.welcome-desc {
  font-size: clamp(0.9rem, 0.5vw + 0.7rem, 1.05rem);
  max-width: 50ch;
  line-height: 1.6;
  margin: 0 0 1.5rem 0;
}

.welcome-cta {
  margin-bottom: 2.5rem;
  box-shadow: 0 10px 15px -3px var(--color-accent-glow), 0 4px 6px -4px var(--color-accent-glow);
}

.suggestions {
  display: flex;
  flex-direction: column;
  gap: 0.75rem;
  width: 100%;
  max-width: 420px;
}

.suggestion-pill {
  background: rgba(255, 255, 255, 0.02);
  border: 1px solid rgba(255, 255, 255, 0.05);
  border-radius: 12px;
  padding: 0.75rem 1rem;
  color: #cbd5e1;
  cursor: pointer;
  text-align: left;
  outline: none;
  font-size: 0.92rem;
  font-family: inherit;
  transition: background-color 0.2s ease, border-color 0.2s ease, color 0.2s ease, transform 0.2s ease;
}

.suggestion-pill:hover {
  background: var(--color-accent-glow);
  border-color: var(--color-accent);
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
  box-shadow: 0 10px 15px -3px rgba(0, 0, 0, 0.3), 0 4px 6px -4px rgba(0, 0, 0, 0.3);
}

.message-bubble-wrapper.user .bubble {
  background: linear-gradient(135deg, var(--color-primary) 0%, var(--color-accent) 100%);
  color: #fff;
  border-bottom-right-radius: 4px;
}

.message-bubble-wrapper.assistant .bubble {
  background: rgba(255, 255, 255, 0.03);
  border: none;
  color: #f1f3f9;
  border-top-left-radius: 4px;
}

.bubble-header-meta {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 0.5rem;
  padding-bottom: 0.25rem;
  gap: 1.5rem;
}

.assistant-label {
  font-size: 0.8rem;
  font-weight: 600;
  color: #2dd4bf;
}

.btn-tts {
  background: rgba(255, 255, 255, 0.04);
  border: 1px solid rgba(255, 255, 255, 0.08);
  color: #cbd5e1;
  padding: 0.25rem 0.5rem;
  font-size: 0.78rem;
  border-radius: 4px;
  cursor: pointer;
  outline: none;
  font-family: inherit;
  transition: background-color 0.2s, border-color 0.2s, color 0.2s;
}

.btn-tts:hover {
  background: var(--color-accent-glow);
  border-color: var(--color-accent);
  color: white;
}

.bubble-text {
  font-size: clamp(0.92rem, 0.4vw + 0.8rem, 1.05rem);
  line-height: 1.6;
  margin: 0;
  white-space: pre-wrap;
  max-width: 65ch;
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
  border: 1px solid rgba(255, 255, 255, 0.1);
  color: #cbd5e1;
  font-size: 0.85rem;
  font-weight: 500;
  padding: 0.5rem 1rem;
  border-radius: 6px;
  cursor: pointer;
  transition: background-color 0.2s, border-color 0.2s, color 0.2s;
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
  align-items: center;
}

.input-chat {
  flex: 1;
  background: rgba(0, 0, 0, 0.2);
  border: 1px solid rgba(255, 255, 255, 0.08);
  border-radius: 12px;
  padding: 1rem;
  color: #f1f3f9;
  font-size: 1rem;
  outline: none;
  transition: border-color 0.2s ease, box-shadow 0.2s ease;
}

.input-chat:focus {
  border-color: var(--color-accent);
  box-shadow: 0 0 10px var(--color-accent-glow);
}

.input-chat:disabled {
  background: rgba(255, 255, 255, 0.01);
  color: #64748b;
  cursor: not-allowed;
}

.btn-send {
  background: linear-gradient(135deg, #2dd4bf 0%, var(--color-accent) 100%);
  color: #fff;
  border: none;
  padding: 1rem 1.75rem;
  border-radius: 12px;
  font-weight: 600;
  cursor: pointer;
  transition: background-color 0.2s, box-shadow 0.2s, transform 0.2s;
}

.btn-send:hover:not(:disabled) {
  transform: translateY(-1px);
  box-shadow: 0 4px 15px var(--color-accent-glow);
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
  background: rgba(255, 255, 255, 0.02);
  border: 1px solid rgba(255, 255, 255, 0.06);
  color: white;
  width: 48px;
  height: 48px;
  border-radius: 50%;
  font-size: 1.25rem;
  cursor: pointer;
  display: flex;
  align-items: center;
  justify-content: center;
  transition: background-color 0.2s, border-color 0.2s;
}

.btn-mic:hover:not(:disabled) {
  border-color: var(--color-accent);
  background: var(--color-accent-glow);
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

.chat-quick-actions {
  display: flex;
  flex-wrap: wrap;
  gap: 0.5rem;
  padding: 0.75rem 2rem 0.25rem;
  justify-content: center;
}

.btn-qa-pill {
  background: rgba(255, 255, 255, 0.02);
  border: 1px solid rgba(255, 255, 255, 0.06);
  font-family: inherit;
  font-size: 0.85rem;
  font-weight: 500;
  color: #cbd5e1;
  padding: 0.5rem 0.9rem;
  border-radius: 9999px;
  cursor: pointer;
  display: flex;
  align-items: center;
  gap: 0.35rem;
  transition: background-color 0.2s, border-color 0.2s, color 0.2s, transform 0.2s;
}

.btn-qa-pill:hover:not(:disabled) {
  background: var(--color-accent-glow);
  border-color: var(--color-accent);
  color: white;
  transform: translateY(-1px);
}

.btn-qa-pill:active:not(:disabled) {
  transform: translateY(0);
}

.btn-qa-pill:disabled {
  opacity: 0.5;
  cursor: not-allowed;
}

.qa-icon {
  font-size: 1rem;
}

@media (max-width: 768px) {
  .ai-main-container {
    padding: 0.75rem !important;
  }

  .chat-workspace {
    flex-direction: column !important;
    border-radius: 12px !important;
    height: calc(100vh - 120px) !important;
  }

  .chat-sidebar {
    width: 100% !important;
    min-width: 100% !important;
    height: 90px !important;
    border-right: none !important;
    border-bottom: 1px solid rgba(255, 255, 255, 0.08) !important;
    flex-direction: row !important;
    overflow-x: auto;
    overflow-y: hidden;
    padding: 0.75rem !important;
    gap: 0.75rem !important;
    align-items: center;
  }

  .btn-new-chat {
    width: auto !important;
    white-space: nowrap;
    padding: 0.5rem 0.75rem !important;
  }

  .conversations-list {
    flex-direction: row !important;
    overflow-x: auto;
    overflow-y: hidden;
    width: 100%;
    height: 100%;
    align-items: center;
  }

  .conversation-item {
    padding: 0.5rem 0.75rem !important;
    white-space: nowrap;
    height: auto !important;
  }

  .btn-delete-conv {
    position: static !important;
    opacity: 1 !important;
    margin-left: 0.35rem;
  }

  .chat-main {
    flex: 1;
    height: calc(100% - 90px) !important;
  }

  .chat-body {
    padding: 1rem !important;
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

/* Audio wave visualizer styles */
.audio-wave-visualizer {
  flex: 1;
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 6px;
  background: rgba(0, 0, 0, 0.25);
  border-radius: 12px;
  height: 50.4px;
  box-sizing: border-box;
  padding: 0 1rem;
}

.wave-bar {
  width: 4px;
  height: 24px;
  background: linear-gradient(to top, var(--color-accent), #2dd4bf);
  border-radius: 2px;
  transition: transform 0.08s ease, opacity 0.08s ease;
  transform-origin: center;
}

/* Mic device selector */
.mic-device-selector {
  display: flex;
  align-items: center;
  gap: 0.75rem;
  padding: 0.5rem 1.5rem;
  font-size: 0.85rem;
  color: rgba(255, 255, 255, 0.5);
}

.mic-select {
  flex: 1;
  background: rgba(0, 0, 0, 0.25);
  border: 1px solid rgba(255, 255, 255, 0.1);
  border-radius: 8px;
  padding: 0.4rem 0.75rem;
  color: #f1f3f9;
  font-size: 0.85rem;
  outline: none;
  max-width: 400px;
}

.mic-select:focus {
  border-color: #6366f1;
}
</style>
