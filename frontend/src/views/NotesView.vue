<template>
  <AppLayout badge="Eslatmalar">
    <div class="notes-container">
      <!-- Main Grid -->
      <main class="notes-grid">
        <!-- Sidebar notes list -->

        <section :class="['notes-sidebar', 'card-glass', { 'mobile-hidden': selectedNote }]">
          <div class="search-actions">
            <input

              v-model="searchQuery"

              type="text"

              placeholder="Qidiruv..."

              class="input-search"

              @input="fetchNotes"
            >

            <button

              class="btn-primary add-btn"

              @click="createNote"
            >
              + Yangi Eslatma
            </button>
          </div>

          <div

            v-if="loadingNotes"

            class="loading-state"
          >
            <span class="spinner" /> Yuklanmoqda...
          </div>

          <div

            v-else-if="notes.length === 0"

            class="empty-state"
          >
            Eslatmalar topilmadi.
          </div>

          <div

            v-else

            class="notes-list"
          >
            <div

              v-for="item in notes"

              :key="item.id"

              class="note-item"

              :class="{ active: selectedNote && selectedNote.id === item.id }"

              @click="selectNote(item)"
            >
              <div class="note-item-meta">
                <h3 class="note-item-title">
                  {{ item.title || 'Sarlavhasiz' }}
                </h3>

                <button

                  class="btn-delete"

                  @click.stop="deleteNote(item.id)"
                >
                  &times;
                </button>
              </div>

              <p class="note-item-snippet">
                {{ item.content ? truncateText(item.content, 60) : 'Matn yo\'q...' }}
              </p>

              <span class="note-item-date">{{ formatDate(item.updated_at) }}</span>
            </div>
          </div>
        </section>

        <!-- Editor Panel -->

        <section

          v-if="selectedNote"

          :class="['editor-section', 'card-glass', { 'mobile-hidden': !selectedNote }]"
        >
          <div class="editor-header">
            <button

              class="btn-mobile-back"

              @click="selectedNote = null"
            >
              &larr; Orqaga
            </button>

            <input

              v-model="selectedNote.title"

              type="text"

              placeholder="Sarlavhani kiriting..."

              class="input-title"

              @blur="saveNote"
            >

            <button

              class="btn-primary"

              @click="saveNote"
            >
              Saqlash
            </button>
          </div>

          <!-- Textarea -->

          <textarea

            v-model="selectedNote.content"

            placeholder="Eslatma matnini bu yerga yozing..."

            class="editor-textarea"

            @blur="saveNote"
          />

          <hr class="divider">

          <!-- Audio attachments area -->

          <div class="audio-panel">
            <h3 class="audio-panel-title">
              Ovozli eslatmalar
            </h3>

            <!-- Recorder Control -->

            <div class="voice-recorder-card">
              <!-- Microphone Device Selection Dropdown -->

              <div

                v-if="audioDevices.length > 0 && !isRecording"

                class="device-select-container"
              >
                <label

                  for="mic-select"

                  class="device-label"
                >Mikrofonni tanlang:</label>

                <select

                  id="mic-select"

                  v-model="selectedAudioDeviceId"

                  class="device-select"
                >
                  <option value="">
                    Tizim tanlagan standart (Default)
                  </option>

                  <option

                    v-for="device in audioDevices"

                    :key="device.deviceId"

                    :value="device.deviceId"
                  >
                    {{ device.label || `Mikrofon (${device.deviceId.slice(0, 8)}...)` }}
                  </option>
                </select>
              </div>

              <div class="recorder-controls">
                <button

                  v-if="!isRecording"

                  class="btn-record"

                  @click="startRecording"
                >
                  🎙️ Yozishni boshlash
                </button>

                <button

                  v-else

                  class="btn-stop-record"

                  @click="stopRecording"
                >
                  🛑 Yozishni yakunlash ({{ recordingDurationSeconds }}s)
                </button>
              </div>

              <!-- Beautiful sound wave visualizer -->

              <div

                v-if="isRecording"

                class="audio-wave-visualizer"
              >
                <div

                  v-for="i in 12"

                  :key="i"

                  class="wave-bar"

                  :style="{

                    transform: `scaleY(${0.15 + (audioLevel / 255) * (0.85 + Math.abs(Math.sin(i * 0.5 + audioLevel * 0.15)) * 1.5)})`,

                    opacity: 0.3 + (audioLevel / 255) * 0.7

                  }"
                />
              </div>

              <div

                v-if="recordingBlobUrl"

                class="recorder-preview"
              >
                <span class="preview-label">Yozuv tayyor:</span>

                <audio

                  :src="recordingBlobUrl"

                  controls

                  class="audio-preview-player"
                />

                <button

                  class="btn-success"

                  :disabled="uploadingRecording"

                  @click="uploadRecording"
                >
                  {{ uploadingRecording ? 'Yuklanmoqda...' : 'Eslatmaga yuklash' }}
                </button>
              </div>
            </div>

            <!-- Attachments list -->

            <div class="media-assets-list">
              <div

                v-for="asset in selectedNote.media_assets"

                :key="asset.id"

                class="asset-item"
              >
                <div class="asset-meta">
                  <span class="asset-name">Yozib olingan ovoz (ID: {{ asset.id.slice(0,8) }})</span>

                  <span class="asset-date">{{ formatDate(asset.created_at) }}</span>
                </div>

                <audio

                  :src="asset.file_url || asset.file"

                  controls

                  class="asset-audio-player"
                />

                <!-- Link with reminder -->

                <div class="reminder-linker">
                  <label class="linker-label">Eslatkich signalga biriktirish:</label>

                  <div class="linker-controls">
                    <select

                      v-model="linkedReminderMap[asset.id]"

                      class="linker-select"
                    >
                      <option :value="null">
                        Biriktirilmagan
                      </option>

                      <option

                        v-for="rem in reminders"

                        :key="rem.id"

                        :value="rem.id"
                      >
                        {{ rem.title }} ({{ formatDate(rem.remind_at) }})
                      </option>
                    </select>

                    <button

                      class="btn-link"

                      @click="linkAssetToReminder(asset.id)"
                    >
                      Ulash
                    </button>
                  </div>
                </div>
              </div>
            </div>
          </div>
        </section>

        <section
          v-else
          class="editor-section-empty card-glass"
        >
          <span class="empty-icon">📝</span>
          <h3>Eslatmani boshlash yoki tanlash uchun chap paneldan foydalaning</h3>
        </section>
    

        <!-- Custom Delete Confirmation Modal (Teleported to body for proper centering) -->
      </main>

      <Teleport to="body">
        <div
          v-if="showDeleteConfirm"
          class="esindami-delete-overlay"
          @click="cancelDelete"
        >
          <div
            class="esindami-delete-modal"
            @click.stop
          >
            <div class="esindami-delete-icon">
              🗑️
            </div>

            <h3 class="esindami-delete-title">
              Eslatmaning o'chirilishi
            </h3>

            <p class="esindami-delete-text">
              Ushbu eslatmani rostdan ham o'chirib tashlamoqchimisiz? Bu amalni orqaga qaytarib bo'lmaydi.
            </p>

            <div class="esindami-delete-actions">
              <button
                type="button"
                class="esindami-btn-cancel"
                @click="cancelDelete"
              >
                Bekor qilish
              </button>

              <button
                type="button"
                class="esindami-btn-confirm"
                @click="confirmDeleteNote"
              >
                Ha, o'chirish
              </button>
            </div>
          </div>
        </div>
      </Teleport>
    </div>
  </AppLayout>
</template>

<script>
import AppLayout from '../components/AppLayout.vue';

import axios from 'axios';

import { useToast } from '../composables/useToast';

export default {

  name: 'NotesView',
  components: { AppLayout },

  data() {

    return {

      mobileMenuOpen: false,

      notes: [],

      reminders: [],

      selectedNote: null,

      searchQuery: '',

      loadingNotes: false,

      // Audios

      mediaRecorder: null,

      audioChunks: [],

      audioContext: null,

      analyser: null,

      animationFrameId: null,

      audioLevel: 0,

      isRecording: false,

      recordingTimer: null,

      recordingDurationSeconds: 0,

      recordingBlob: null,

      recordingBlobUrl: null,

      uploadingRecording: false,

      audioDevices: [],

      selectedAudioDeviceId: '',

      // Mappings

      linkedReminderMap: {},

      showDeleteConfirm: false,

      noteIdToDelete: null

    };

  },

  created() {

    this.fetchNotes();

    this.fetchReminders();

    this.loadAudioDevices();

    if (navigator.mediaDevices && navigator.mediaDevices.addEventListener) {

      navigator.mediaDevices.addEventListener('devicechange', this.loadAudioDevices);

    }

  },

  methods: {

    getHeaders() {

      const token = localStorage.getItem('access_token') || localStorage.getItem('access');

      return token ? { Authorization: `Bearer ${token}` } : {};

    },

    async fetchNotes() {

      this.loadingNotes = true;

      try {

        const headers = this.getHeaders();

        const res = await axios.get('/api/v1/notes/', {

          headers,

          params: { search: this.searchQuery }

        });

        this.notes = res.data;

      } catch (err) {

        console.error('Error fetching notes:', err);

      } finally {

        this.loadingNotes = false;

      }

    },

    async fetchReminders() {

      try {

        const headers = this.getHeaders();

        const res = await axios.get('/api/v1/reminders/', { headers });

        this.reminders = res.data;

      } catch (err) {

        console.error('Error fetching reminders:', err);

      }

    },

    selectNote(note) {

      this.selectedNote = { ...note };

      // Map existing reminders if linked

      if (note.media_assets) {

        note.media_assets.forEach(asset => {

          // Find if any reminder has this audio file

          const linkedRem = this.reminders.find(r => r.audio_file === asset.id);

          this.linkedReminderMap[asset.id] = linkedRem ? linkedRem.id : null;

        });

      }

      this.clearRecorder();

    },

    async createNote() {

      try {

        const headers = this.getHeaders();

        const res = await axios.post('/api/v1/notes/', {

          title: 'Yangi Eslatma',

          content: ''

        }, { headers });

        this.notes.unshift(res.data);

        this.selectNote(res.data);

      } catch (err) {

        console.error('Error creating note:', err);

      }

    },

    async saveNote() {

      if (!this.selectedNote) return;

      try {

        const headers = this.getHeaders();

        const res = await axios.patch(`/api/v1/notes/${this.selectedNote.id}/`, {

          title: this.selectedNote.title,

          content: this.selectedNote.content

        }, { headers });

        // Update item in local list

        const idx = this.notes.findIndex(n => n.id === this.selectedNote.id);

        if (idx !== -1) {

          this.notes.splice(idx, 1, res.data);

        }

      } catch (err) {

        console.error('Error updating note:', err);

      }

    },

    deleteNote(id) {

      this.noteIdToDelete = id;

      this.showDeleteConfirm = true;

    },

    cancelDelete() {

      this.showDeleteConfirm = false;

      this.noteIdToDelete = null;

    },

    async confirmDeleteNote() {

      if (!this.noteIdToDelete) return;

      const id = this.noteIdToDelete;

      const toast = useToast();

      try {

        const headers = this.getHeaders();

        await axios.delete(`/api/v1/notes/${id}/`, { headers });

        this.notes = this.notes.filter(n => n.id !== id);

        if (this.selectedNote && this.selectedNote.id === id) {

          this.selectedNote = null;

        }

        toast.success("Qayd muvaffaqiyatli o'chirildi.");

      } catch (err) {

        console.error('Error deleting note:', err);

        toast.error("Qaydni o'chirishda xatolik yuz berdi.");

      } finally {

        this.cancelDelete();

      }

    },

    async loadAudioDevices() {

      try {

        const devices = await navigator.mediaDevices.enumerateDevices();

        this.audioDevices = devices.filter(d => d.kind === 'audioinput');

      } catch (err) {

        console.warn('Error enumerating audio devices:', err);

      }

    },

    // Voice execution (Modern MediaRecorder API)

    async startRecording() {

      this.audioChunks = [];

      this.recordingBlobUrl = null;

      this.recordingBlob = null;

      try {

        // Request audio with professional voice filters and selected device

        const constraints = {

          audio: {

            echoCancellation: true,

            noiseSuppression: true,

            autoGainControl: true,

            deviceId: this.selectedAudioDeviceId ? { exact: this.selectedAudioDeviceId } : undefined

          }

        };

        const stream = await navigator.mediaDevices.getUserMedia(constraints);

        // --- WebRTC Mic Diagnostics ---

        const tracks = stream.getAudioTracks();

        console.log('--- MIC DIAGNOSTICS ---');

        console.log('Tracks count:', tracks.length);

        if (tracks.length > 0) {

          const t = tracks[0];

          console.log('Label:', t.label);

          console.log('Enabled:', t.enabled);

          console.log('Muted:', t.muted);

          console.log('ReadyState:', t.readyState);

        }

        console.log('------------------------');

        // ------------------------------

        // Setup analyser for sound equalizer visualization

        const AudioContextClass = window.AudioContext || window.webkitAudioContext;

        this.audioContext = new AudioContextClass();

        const source = this.audioContext.createMediaStreamSource(stream);

        this.analyser = this.audioContext.createAnalyser();

        this.analyser.fftSize = 64; // small bin for visual frequency levels

        source.connect(this.analyser);

        // Dynamically detect supported high quality audio mimeTypes

        const supportedTypes = [

          'audio/webm;codecs=opus',

          'audio/webm',

          'audio/ogg;codecs=opus',

          'audio/ogg',

          'audio/mp4',

          'audio/aac',

          'audio/wav'

        ];

        let selectedMime = '';

        for (const type of supportedTypes) {

          if (MediaRecorder.isTypeSupported(type)) {

            selectedMime = type;

            break;

          }

        }

        const options = selectedMime ? { mimeType: selectedMime } : {};

        this.mediaRecorder = new MediaRecorder(stream, options);

        this.mediaRecorder.ondataavailable = (event) => {

          console.log('Chunk received. Size:', event.data.size, 'bytes');

          if (event.data.size > 0) {

            this.audioChunks.push(event.data);

          }

        };

        this.mediaRecorder.onstop = () => {

          const actualMime = this.mediaRecorder.mimeType || 'audio/webm';

          this.recordingBlob = new Blob(this.audioChunks, { type: actualMime });

          console.log('Recording stopped. Total chunks:', this.audioChunks.length);

          console.log('Blob assembled. Size:', this.recordingBlob.size, 'bytes, Type:', actualMime);

          this.recordingBlobUrl = URL.createObjectURL(this.recordingBlob);

          stream.getTracks().forEach(track => track.stop());

        };

        this.mediaRecorder.start(1000); // 1-second timeslices for robust streaming capture

        this.isRecording = true;

        this.recordingDurationSeconds = 0;

        // Start visualizer animation loop

        this.audioLevel = 0;

        this.animateVisualizer();

        this.recordingTimer = setInterval(() => {

          this.recordingDurationSeconds++;

        }, 1000);

      } catch (err) {

        alert('Kamera yoki mikrofon ruxsati berilmagan!');

        console.error('MediaRecorder start error:', err);

      }

    },

    animateVisualizer() {

      if (!this.isRecording || !this.analyser) {

        this.audioLevel = 0;

        return;

      }

      const bufferLength = this.analyser.frequencyBinCount;

      const dataArray = new Uint8Array(bufferLength);

      this.analyser.getByteFrequencyData(dataArray);

      let sum = 0;

      for (let i = 0; i < bufferLength; i++) {

        sum += dataArray[i];

      }

      const average = sum / bufferLength;

      this.audioLevel = average;

      this.animationFrameId = requestAnimationFrame(this.animateVisualizer);

    },

    stopRecording() {

      if (this.mediaRecorder && this.isRecording) {

        this.mediaRecorder.stop();

        this.isRecording = false;

        clearInterval(this.recordingTimer);

        if (this.animationFrameId) {

          cancelAnimationFrame(this.animationFrameId);

          this.animationFrameId = null;

        }

        if (this.audioContext) {

          if (this.audioContext.state !== 'closed') {

            this.audioContext.close();

          }

          this.audioContext = null;

        }

        this.analyser = null;

        this.audioLevel = 0;

      }

    },

    clearRecorder() {

      this.isRecording = false;

      clearInterval(this.recordingTimer);

      this.recordingDurationSeconds = 0;

      this.recordingBlobUrl = null;

      this.recordingBlob = null;

      this.audioLevel = 0;

      if (this.mediaRecorder) {

        if (this.mediaRecorder.state !== 'inactive') {

          this.mediaRecorder.stop();

        }

        this.mediaRecorder = null;

      }

      if (this.animationFrameId) {

        cancelAnimationFrame(this.animationFrameId);

        this.animationFrameId = null;

      }

      if (this.audioContext) {

        if (this.audioContext.state !== 'closed') {

          this.audioContext.close();

        }

        this.audioContext = null;

      }

      this.analyser = null;

    },

    async uploadRecording() {

      if (!this.selectedNote || !this.recordingBlob) return;

      this.uploadingRecording = true;

      try {

        const headers = this.getHeaders();

        headers['Content-Type'] = 'multipart/form-data';

        // Detect extension from MIME type to prevent playback silence container mismatch

        const mimeType = this.recordingBlob.type || 'audio/webm';

        let extension = 'webm';

        if (mimeType.includes('wav')) extension = 'wav';

        else if (mimeType.includes('mp4')) extension = 'mp4';

        else if (mimeType.includes('ogg')) extension = 'ogg';

        else if (mimeType.includes('aac')) extension = 'aac';

        const formData = new FormData();

        formData.append('file', this.recordingBlob, `voice_recording.${extension}`);

        formData.append('duration', this.recordingDurationSeconds.toString());

        const res = await axios.post(

          `/api/v1/notes/${this.selectedNote.id}/upload-audio/`,

          formData,

          { headers }

        );

        if (!this.selectedNote.media_assets) {

          this.selectedNote.media_assets = [];

        }

        this.selectedNote.media_assets.push(res.data);

        this.linkedReminderMap[res.data.id] = null;

        // Update list item too

        const idx = this.notes.findIndex(n => n.id === this.selectedNote.id);

        if (idx !== -1) {

          this.notes[idx].media_assets = this.selectedNote.media_assets;

        }

        this.clearRecorder();

      } catch (err) {

        console.error('Error uploading recording:', err);

      } finally {

        this.uploadingRecording = false;

      }

    },

    async linkAssetToReminder(assetId) {

      const reminderId = this.linkedReminderMap[assetId];

      try {

        const headers = this.getHeaders();

        if (reminderId) {

          // Put the audio attachment inside the reminder record

          await axios.patch(`/api/v1/reminders/${reminderId}/`, {

            audio_file: assetId

          }, { headers });

          alert('Muvaffaqiyatli biriktirildi!');

        } else {

          // If unselected, clear the relation setting

          // We look for reminder that has this audio file, and clear it

          const linkedRem = this.reminders.find(r => r.audio_file === assetId);

          if (linkedRem) {

            await axios.patch(`/api/v1/reminders/${linkedRem.id}/`, {

              audio_file: null

            }, { headers });

            alert('Biriktiruv bekor qilindi.');

          }

        }

        await this.fetchReminders();

      } catch (err) {

        console.error('Error linking reminder:', err);

        alert('Eslatkichga biriktirishda xato yuz berdi.');

      }

    },

    // Tools

    truncateText(txt, limit) {

      if (txt.length <= limit) return txt;

      return txt.slice(0, limit) + '...';

    },

    formatDate(dateStr) {

      if (!dateStr) return '';

      const date = new Date(dateStr);

      return date.toLocaleString('uz-UZ', {

        year: 'numeric',

        month: 'short',

        day: '2-digit',

        hour: '2-digit',

        minute: '2-digit'

      });

    }

  }

};

</script>

<style scoped>
.notes-container {
  display: flex;
  flex-direction: column;
  height: 100%;
  width: 100%;
  padding: 1.5rem 2.0rem;
  box-sizing: border-box;
}

.notes-grid {
  display: flex;
  gap: 1.5rem;
  flex: 1;
  min-height: 0;
}


.notes-page-wrap {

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

.notes-header {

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

/* Grid Layout */

.notes-grid {

  display: grid;

  grid-template-columns: 350px 1vmax 1fr;

  flex: 1;

  padding: 1.5rem 2.0rem;

  gap: 1rem;

}

.card-glass {

  background: rgba(255, 255, 255, 0.03);

  backdrop-filter: blur(20px);

  border: 1px solid rgba(255, 255, 255, 0.06);

  border-radius: 16px;

  padding: 1.5rem;

  box-shadow: 0 8px 32px 0 rgba(0, 0, 0, 0.37);

  display: flex;

  flex-direction: column;

}

/* Sidebar notes styling */

.notes-sidebar {

  display: flex;

  flex-direction: column;

  height: calc(100vh - 180px);

}

.search-actions {

  display: flex;

  flex-direction: column;

  gap: 0.75rem;

  margin-bottom: 1.5rem;

}

.input-search {

  background: rgba(0, 0, 0, 0.2);

  border: 1px solid rgba(255, 255, 255, 0.1);

  border-radius: 8px;

  padding: 0.75rem 1rem;

  color: #f1f3f9;

  outline: none;

  transition: all 0.3s ease;

}

.input-search:focus {

  border-color: #6366f1;

  box-shadow: 0 0 10px rgba(99, 102, 241, 0.2);

}

.add-btn {

  width: 100%;

}

.notes-list {

  flex: 1;

  overflow-y: auto;

  display: flex;

  flex-direction: column;

  gap: 0.75rem;

  padding-right: 0.25rem;

}

.note-item {

  background: rgba(255, 255, 255, 0.01);

  border: 1px solid rgba(255, 255, 255, 0.04);

  border-radius: 12px;

  padding: 1rem;

  cursor: pointer;

  transition: all 0.25s ease;

}

.note-item:hover {

  background: rgba(255, 255, 255, 0.04);

  border-color: rgba(255, 255, 255, 0.1);

}

.note-item.active {

  background: rgba(99, 102, 241, 0.15);

  border-color: #6366f1;

}

.note-item-meta {

  display: flex;

  justify-content: space-between;

  align-items: center;

  margin-bottom: 0.5rem;

}

.note-item-title {

  font-size: 1.05rem;

  font-weight: 600;

  color: #fff;

  margin: 0;

}

.btn-delete {

  background: none;

  border: none;

  color: #ef4444;

  font-size: 1.4rem;

  cursor: pointer;

  line-height: 1;

  padding: 0 4px;

  opacity: 0.6;

  transition: opacity 0.2s;

}

.btn-delete:hover {

  opacity: 1;

}

.note-item-snippet {

  font-size: 0.88rem;

  color: #94a3b8;

  margin: 0 0 0.5rem 0;

  line-height: 1.4;

}

.note-item-date {

  font-size: 0.75rem;

  color: #64748b;

}

/* Editor Panel styling */

.editor-section {

  grid-column: 3;

  height: calc(100vh - 180px);

  overflow-y: auto;

}

.editor-header {

  display: flex;

  justify-content: space-between;

  align-items: center;

  gap: 1rem;

  margin-bottom: 1.5rem;

}

.input-title {

  background: none;

  border: none;

  font-size: 1.5rem;

  font-weight: 700;

  color: #fff;

  outline: none;

  flex: 1;

  border-bottom: 2px solid transparent;

  padding-bottom: 0.25rem;

}

.input-title:focus {

  border-bottom-color: rgba(99, 102, 241, 0.4);

}

.editor-textarea {

  background: rgba(0, 0, 0, 0.1);

  border: 1px solid rgba(255, 255, 255, 0.05);

  border-radius: 12px;

  padding: 1.5rem;

  font-size: 1.05rem;

  color: #e2e8f0;

  line-height: 1.6;

  outline: none;

  resize: none;

  min-height: 250px;

  margin-bottom: 1.5rem;

  transition: all 0.3s;

}

.editor-textarea:focus {

  border-color: rgba(99, 102, 241, 0.3);

  background: rgba(0, 0, 0, 0.15);

}

.divider {

  border: 0;

  height: 1px;

  background: rgba(255, 255, 255, 0.08);

  margin-bottom: 1.5rem;

}

/* Voice Recorder controls */

.audio-panel {

  display: flex;

  flex-direction: column;

  gap: 1.5rem;

}

.audio-panel-title {

  font-size: 1.2rem;

  font-weight: 600;

  color: #fff;

  margin: 0;

}

.voice-recorder-card {

  background: rgba(0, 0, 0, 0.2);

  border: 1px solid rgba(255, 255, 255, 0.05);

  border-radius: 12px;

  padding: 1.25rem;

  display: flex;

  flex-direction: column;

  gap: 1rem;

}

.recorder-controls {

  display: flex;

  align-items: center;

}

.btn-record {

  background: rgb(239, 68, 68);

  color: white;

  border: none;

  padding: 0.75rem 1.5rem;

  border-radius: 8px;

  font-weight: 600;

  cursor: pointer;

  transition: transform 0.2s, background-color 0.2s;

  box-shadow: 0 0 15px rgba(239, 68, 68, 0.3);

}

.btn-record:hover {

  background: rgb(220, 38, 38);

  transform: scale(1.02);

}

.btn-stop-record {

  background: rgb(202, 138, 4);

  color: white;

  border: none;

  padding: 0.75rem 1.5rem;

  border-radius: 8px;

  font-weight: 600;

  cursor: pointer;

  animation: pulse-border 1.5s infinite;

}

@keyframes pulse-border {

  0% { box-shadow: 0 0 0 0 rgba(202, 138, 4, 0.4); }

  70% { box-shadow: 0 0 0 10px rgba(202, 138, 4, 0); }

  100% { box-shadow: 0 0 0 0 rgba(202, 138, 4, 0); }

}

.recorder-preview {

  display: flex;

  align-items: center;

  gap: 1rem;

  background: rgba(255, 255, 255, 0.03);

  padding: 0.75rem;

  border-radius: 8px;

  border: 1px solid rgba(255, 255, 255, 0.03);

}

.preview-label {

  font-size: 0.88rem;

  color: #94a3b8;

}

.audio-preview-player {

  height: 36px;

  flex: 1;

}

/* Audio list files */

.media-assets-list {

  display: flex;

  flex-direction: column;

  gap: 1rem;

}

.asset-item {

  background: rgba(255, 255, 255, 0.02);

  border: 1px solid rgba(255, 255, 255, 0.05);

  border-radius: 12px;

  padding: 1.25rem;

  display: flex;

  flex-direction: column;

  gap: 1rem;

}

.asset-meta {

  display: flex;

  justify-content: space-between;

  align-items: center;

}

.asset-name {

  font-size: 0.95rem;

  font-weight: 500;

  color: #cbd5e1;

}

.asset-date {

  font-size: 0.75rem;

  color: #64748b;

}

.asset-audio-player {

  width: 100%;

  height: 40px;

}

/* Link widget */

.reminder-linker {

  background: rgba(0, 0, 0, 0.15);

  border-radius: 8px;

  padding: 0.75rem;

  display: flex;

  flex-direction: column;

  gap: 0.5rem;

}

.linker-label {

  font-size: 0.82rem;

  color: #94a3b8;

  font-weight: 500;

}

.linker-controls {

  display: flex;

  gap: 0.75rem;

}

.linker-select {

  flex: 1;

  background: rgba(0, 0, 0, 0.25);

  border: 1px solid rgba(255, 255, 255, 0.1);

  color: #e2e8f0;

  padding: 0.5rem;

  border-radius: 6px;

  outline: none;

}

.btn-link {

  background: #6366f1;

  color: white;

  border: none;

  font-size: 0.88rem;

  font-weight: 600;

  padding: 0.5rem 1rem;

  border-radius: 6px;

  cursor: pointer;

  transition: background-color 0.2s;

}

.btn-link:hover {

  background: #4f46e5;

}

/* Empty pane design */

.editor-section-empty {

  grid-column: 3;

  display: flex;

  flex-direction: column;

  align-items: center;

  justify-content: center;

  height: calc(100vh - 180px);

  text-align: center;

  color: #64748b;

}

.empty-icon {

  font-size: 3.5rem;

  margin-bottom: 1.5rem;

}

.editor-section-empty h3 {

  font-size: 1.2rem;

  font-weight: 500;

  max-width: 400px;

  line-height: 1.5;

}

/* Utilities Buttons */

.btn-primary {

  background: linear-gradient(135deg, #2dd4bf 0%, #6366f1 100%);

  color: #fff;

  border: none;

  padding: 0.75rem 1.5rem;

  border-radius: 8px;

  font-weight: 600;

  cursor: pointer;

  transition: all 0.3s;

  box-shadow: 0 4px 15px rgba(99, 102, 241, 0.2);

}

.btn-primary:hover {

  transform: translateY(-1px);

  box-shadow: 0 6px 20px rgba(99, 102, 241, 0.35);

}

.btn-success {

  background: rgb(34, 197, 94);

  color: white;

  border: none;

  padding: 0.5rem 1rem;

  border-radius: 6px;

  font-weight: 600;

  cursor: pointer;

}

.btn-success:hover {

  background: rgb(22, 163, 74);

}

.btn-success:disabled {

  background: #64748b;

  cursor: not-allowed;

}

.spinner {

  display: inline-block;

  width: 1rem;

  height: 1rem;

  border: 2px solid rgba(255, 255, 255, 0.3);

  border-radius: 50%;

  border-top-color: #fff;

  animation: spin 1s ease-in-out infinite;

}

@keyframes spin {

  to { transform: rotate(360deg); }

}

/* Audio wave visualizer styles */

.audio-wave-visualizer {

  display: flex;

  align-items: center;

  justify-content: center;

  gap: 6px;

  height: 50px;

  margin: 1.25rem 0;

  padding: 0.75rem;

  background: rgba(255, 255, 255, 0.03);

  border-radius: 12px;

  border: 1px solid rgba(255, 255, 255, 0.06);

  box-shadow: 0 4px 15px rgba(0, 0, 0, 0.2);

}

.wave-bar {

  width: 5px;

  height: 35px;

  background: linear-gradient(to top, #6366f1, #2dd4bf);

  border-radius: 3px;

  transition: transform 0.08s ease, opacity 0.08s ease;

  transform-origin: center;

}

/* Microphone Device Select styles */

.device-select-container {

  margin-bottom: 1.25rem;

  display: flex;

  flex-direction: column;

  gap: 0.5rem;

  width: 100%;

}

.device-label {

  font-size: 0.85rem;

  color: #94a3b8;

  font-weight: 500;

  text-align: left;

}

.device-select {

  background: rgba(0, 0, 0, 0.25);

  border: 1px solid rgba(255, 255, 255, 0.1);

  color: #e2e8f0;

  padding: 0.6rem 0.8rem;

  border-radius: 8px;

  outline: none;

  font-size: 0.88rem;

  width: 100%;

  cursor: pointer;

  transition: all 0.2s ease;

}

.device-select:focus {

  border-color: #6366f1;

  box-shadow: 0 0 0 2px rgba(99, 102, 241, 0.2);

}

.device-select option {

  background: #181620;

  color: #e2e8f0;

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

@media (max-width: 900px) {

  .notes-header {

    padding: 1.2rem 1.5rem;

  }

  .navigation-group {

    display: none;

  }

  .mobile-nav-toggle {

    display: flex;

  }

  .notes-page-wrap {

    margin: 0;

    min-height: 100dvh;

    border-radius: 0;

    border: none;

  }

}

@media (max-width: 768px) {

  .notes-grid {

    grid-template-columns: 1fr !important;

    padding: 1rem !important;

    gap: 1rem;

  }

  .notes-sidebar.mobile-hidden {

    display: none !important;

  }

  .editor-section.mobile-hidden {

    display: none !important;

  }

  .editor-section-empty {

    display: none !important;

  }

  .btn-mobile-back {

    display: flex !important;

    align-items: center;

    background: rgba(255, 255, 255, 0.05);

    border: 1px solid rgba(255, 255, 255, 0.1);

    color: #cbd5e1;

    padding: 0.5rem 0.8rem;

    border-radius: 6px;

    font-size: 0.85rem;

    font-weight: 600;

    cursor: pointer;

    margin-right: 0.5rem;

  }

}

/* Base mobile elements hide state */

.btn-mobile-back {

  display: none;

}

</style>
