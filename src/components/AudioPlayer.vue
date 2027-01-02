<script setup>
import { onUnmounted, shallowRef, watch } from 'vue'
import AppIcon from './AppIcon.vue'

const props = defineProps({
  src: { type: String, required: true },
  isDark: { type: Boolean, default: false },
})

const audioRef = shallowRef(null)
const isPlaying = shallowRef(false)
const currentTime = shallowRef(0)
const duration = shallowRef(0)
const playError = shallowRef(false)

watch(
  () => props.src,
  () => {
    if (audioRef.value) {
      audioRef.value.pause()
      audioRef.value.currentTime = 0
    }
    isPlaying.value = false
    currentTime.value = 0
    duration.value = 0
    playError.value = false
  }
)

onUnmounted(() => {
  if (audioRef.value) audioRef.value.pause()
})

async function togglePlay() {
  const el = audioRef.value
  if (!el) return
  playError.value = false
  if (isPlaying.value) {
    el.pause()
    isPlaying.value = false
    return
  }
  try {
    await el.play()
    isPlaying.value = true
  } catch {
    playError.value = true
    isPlaying.value = false
  }
}

function onTimeUpdate(e) {
  currentTime.value = e.target.currentTime || 0
}

function onLoadedMetadata(e) {
  duration.value = e.target.duration || 0
}

function onEnded() {
  isPlaying.value = false
  currentTime.value = 0
}

function seek(e) {
  const el = audioRef.value
  if (!el || !duration.value) return
  const rect = e.currentTarget.getBoundingClientRect()
  const ratio = Math.min(Math.max((e.clientX - rect.left) / rect.width, 0), 1)
  el.currentTime = ratio * duration.value
}

function formatSec(sec) {
  if (!sec || Number.isNaN(sec)) return '0:00'
  const m = Math.floor(sec / 60)
  const s = Math.floor(sec % 60)
  return `${m}:${String(s).padStart(2, '0')}`
}
</script>

<template>
  <div
    class="flex items-center gap-3 px-3.5 py-2.5 rounded-xl border"
    :class="isDark
      ? 'bg-[#101012] border-white/[0.08]'
      : 'bg-[#f7f5f0] border-stone-900/[0.07]'"
  >
    <audio
      ref="audioRef"
      :src="src"
      preload="none"
      @timeupdate="onTimeUpdate"
      @loadedmetadata="onLoadedMetadata"
      @ended="onEnded"
      @error="playError = true; isPlaying = false"
    />

    <button
      type="button"
      :aria-label="isPlaying ? '暂停朗读' : '播放英文原声'"
      class="w-8 h-8 rounded-full flex items-center justify-center shrink-0 transition-colors"
      :class="isPlaying
        ? 'bg-[#b5342d] dark:bg-[#d9534f] text-white'
        : isDark
          ? 'bg-[#f2efe9] text-stone-950 hover:bg-white'
          : 'bg-stone-900 text-white hover:bg-stone-800'"
      @click="togglePlay"
    >
      <AppIcon :name="isPlaying ? 'pause' : 'play'" :size="13" :filled="true" />
    </button>

    <div class="flex-1 min-w-0">
      <div class="flex items-center justify-between text-[11px] mb-1.5">
        <span class="font-medium inline-flex items-center gap-1" :class="isDark ? 'text-stone-300' : 'text-stone-700'">
          <AppIcon name="volume-2" :size="12" />
          {{ playError ? '音频暂无法内播' : '原声朗读' }}
        </span>
        <span class="tabular-nums" :class="isDark ? 'text-stone-400' : 'text-stone-500'">
          {{ formatSec(currentTime) }} / {{ formatSec(duration) }}
        </span>
      </div>

      <div
        role="progressbar"
        :aria-valuenow="duration ? Math.round((currentTime / duration) * 100) : 0"
        aria-valuemin="0"
        aria-valuemax="100"
        class="h-1.5 rounded-full overflow-hidden cursor-pointer"
        :class="isDark ? 'bg-white/10' : 'bg-stone-900/10'"
        @click="seek"
      >
        <div
          class="h-full rounded-full transition-all duration-100 bg-[#b5342d] dark:bg-[#d9534f]"
          :style="{ width: duration ? `${(currentTime / duration) * 100}%` : '0%' }"
        ></div>
      </div>
    </div>

    <a
      :href="src"
      target="_blank"
      rel="noopener noreferrer"
      title="新窗口打开 MP3"
      class="text-xs opacity-60 hover:opacity-100 transition-opacity p-1"
    >
      <AppIcon name="external-link" :size="13" />
    </a>
  </div>
</template>
