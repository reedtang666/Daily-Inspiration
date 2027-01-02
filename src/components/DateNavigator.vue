<script setup>
import { computed, onMounted, onUnmounted, shallowRef, watch } from 'vue'
import AppIcon from './AppIcon.vue'

const props = defineProps({
  dates: { type: Array, required: true },
  currentDate: { type: String, required: true },
  calendar: {
    type: Object,
    default: () => ({ weekday: '', lunar_text: '', badges: [] }),
  },
  hasOlder: { type: Boolean, default: false },
  hasNewer: { type: Boolean, default: false },
  isSaved: { type: Boolean, default: false },
  isDark: { type: Boolean, default: false },
})

const emit = defineEmits(['select-date', 'older', 'newer', 'toggle-save', 'copy-all'])

const isOpen = shallowRef(false)
const viewMonth = shallowRef(new Date())
const containerRef = shallowRef(null)
const copied = shallowRef(false)

watch(
  () => props.currentDate,
  (val) => {
    if (!val) return
    const [y, m] = val.split('-').map(Number)
    if (y && m) viewMonth.value = new Date(y, m - 1, 1)
  },
  { immediate: true }
)

const availableSet = computed(() => new Set(props.dates.map(d => d.date)))

const monthLabel = computed(() => {
  const y = viewMonth.value.getFullYear()
  const m = viewMonth.value.getMonth() + 1
  return `${y} 年 ${m} 月`
})

const calendarCells = computed(() => {
  const y = viewMonth.value.getFullYear()
  const m = viewMonth.value.getMonth()
  const firstDay = new Date(y, m, 1).getDay()
  const total = new Date(y, m + 1, 0).getDate()
  const cells = []
  for (let i = 0; i < firstDay; i++) cells.push({ day: null, date: null })
  for (let d = 1; d <= total; d++) {
    const dateStr = `${y}-${String(m + 1).padStart(2, '0')}-${String(d).padStart(2, '0')}`
    cells.push({
      day: d,
      date: dateStr,
      available: availableSet.value.has(dateStr),
      selected: dateStr === props.currentDate,
    })
  }
  return cells
})

function shiftMonth(delta) {
  const next = new Date(viewMonth.value)
  next.setMonth(next.getMonth() + delta)
  viewMonth.value = next
}

function pickDate(dateStr) {
  if (!dateStr || !availableSet.value.has(dateStr)) return
  emit('select-date', dateStr)
  isOpen.value = false
}

function handleCopyAll() {
  emit('copy-all')
  copied.value = true
  setTimeout(() => {
    copied.value = false
  }, 1800)
}

function onDocClick(e) {
  if (!isOpen.value) return
  if (containerRef.value && !containerRef.value.contains(e.target)) {
    isOpen.value = false
  }
}

function onKeydown(e) {
  if (e.key === 'Escape' && isOpen.value) isOpen.value = false
}

onMounted(() => {
  document.addEventListener('click', onDocClick)
  document.addEventListener('keydown', onKeydown)
})

onUnmounted(() => {
  document.removeEventListener('click', onDocClick)
  document.removeEventListener('keydown', onKeydown)
})
</script>

<template>
  <section class="mb-7 flex flex-col md:flex-row md:items-end justify-between gap-4">
    <!-- Left: Date Picker + Traditional Calendar Metadata -->
    <div class="space-y-2.5">
      <div ref="containerRef" class="relative inline-flex items-center gap-1.5">
        <button
          type="button"
          :disabled="!hasOlder"
          title="前一天"
          aria-label="前一天"
          class="w-9 h-9 rounded-xl border flex items-center justify-center transition-colors disabled:opacity-30 disabled:cursor-not-allowed"
          :class="isDark
            ? 'bg-[#17171a] border-white/10 text-stone-300 hover:border-white/25 hover:text-white'
            : 'bg-white border-stone-900/[0.09] text-stone-700 hover:border-stone-900/25'"
          @click="emit('older')"
        >
          <AppIcon name="chevron-left" :size="15" />
        </button>

        <button
          type="button"
          aria-haspopup="dialog"
          :aria-expanded="isOpen"
          class="h-9 px-3.5 rounded-xl border text-sm font-medium inline-flex items-center gap-2.5 transition-colors tabular-nums"
          :class="isDark
            ? 'bg-[#17171a] border-white/10 text-stone-100 hover:border-white/25'
            : 'bg-white border-stone-900/[0.09] text-stone-900 hover:border-stone-900/25'"
          @click.stop="isOpen = !isOpen"
        >
          <AppIcon name="calendar" :size="14" class="opacity-70" />
          <span>{{ currentDate || '加载中…' }}</span>
          <AppIcon :name="isOpen ? 'chevron-up' : 'chevron-down'" :size="14" class="opacity-55" />
        </button>

        <button
          type="button"
          :disabled="!hasNewer"
          title="后一天"
          aria-label="后一天"
          class="w-9 h-9 rounded-xl border flex items-center justify-center transition-colors disabled:opacity-30 disabled:cursor-not-allowed"
          :class="isDark
            ? 'bg-[#17171a] border-white/10 text-stone-300 hover:border-white/25 hover:text-white'
            : 'bg-white border-stone-900/[0.09] text-stone-700 hover:border-stone-900/25'"
          @click="emit('newer')"
        >
          <AppIcon name="chevron-right" :size="15" />
        </button>

        <!-- Calendar Popover -->
        <div
          v-if="isOpen"
          class="absolute left-0 top-full mt-2 w-[304px] p-4 rounded-2xl border shadow-2xl z-50"
          :class="isDark ? 'bg-[#17171a] border-white/10' : 'bg-white border-stone-900/10'"
          @click.stop
        >
          <div class="flex items-center justify-between mb-3">
            <button
              type="button"
              class="w-8 h-8 rounded-lg flex items-center justify-center"
              :class="isDark ? 'hover:bg-white/10' : 'hover:bg-stone-100'"
              @click="shiftMonth(-1)"
            >
              <AppIcon name="chevron-left" :size="15" />
            </button>
            <span class="text-sm font-semibold tabular-nums">{{ monthLabel }}</span>
            <button
              type="button"
              class="w-8 h-8 rounded-lg flex items-center justify-center"
              :class="isDark ? 'hover:bg-white/10' : 'hover:bg-stone-100'"
              @click="shiftMonth(1)"
            >
              <AppIcon name="chevron-right" :size="15" />
            </button>
          </div>

          <div class="grid grid-cols-7 gap-1 mb-1.5 text-center text-[11px]" :class="isDark ? 'text-stone-500' : 'text-stone-400'">
            <span v-for="w in ['日', '一', '二', '三', '四', '五', '六']" :key="w">{{ w }}</span>
          </div>

          <div class="grid grid-cols-7 gap-1">
            <template v-for="(cell, idx) in calendarCells" :key="idx">
              <button
                v-if="cell.day"
                type="button"
                :disabled="!cell.available"
                class="relative w-9 h-9 rounded-lg text-xs font-medium tabular-nums flex items-center justify-center transition-colors"
                :class="[
                  cell.selected
                    ? isDark
                      ? 'bg-[#f2efe9] text-stone-950 font-semibold'
                      : 'bg-stone-900 text-white font-semibold'
                    : cell.available
                      ? isDark
                        ? 'text-stone-200 hover:bg-white/10'
                        : 'text-stone-800 hover:bg-stone-100'
                      : isDark
                        ? 'text-stone-700 cursor-not-allowed'
                        : 'text-stone-300 cursor-not-allowed',
                ]"
                @click="pickDate(cell.date)"
              >
                {{ cell.day }}
                <span
                  v-if="cell.available && !cell.selected"
                  class="absolute bottom-1 w-1 h-1 rounded-full bg-[#b5342d] dark:bg-[#d9534f]"
                ></span>
              </button>
              <div v-else class="w-9 h-9"></div>
            </template>
          </div>
        </div>
      </div>

      <!-- Lunar & Solar Term Line -->
      <div class="flex flex-wrap items-center gap-2 text-sm">
        <span class="font-serif text-lg sm:text-xl font-semibold tracking-wide">
          {{ calendar.lunar_text }}
        </span>
        <span
          v-if="calendar.weekday"
          class="text-xs px-2 py-0.5 rounded-md"
          :class="isDark ? 'bg-white/[0.06] text-stone-300' : 'bg-stone-900/[0.05] text-stone-600'"
        >
          {{ calendar.weekday }}
        </span>
        <span
          v-for="badge in calendar.badges"
          :key="badge"
          class="text-xs font-medium px-2.5 py-0.5 rounded-md border"
          :class="isDark
            ? 'bg-[#d9534f]/15 border-[#d9534f]/35 text-[#f4a29e]'
            : 'bg-[#b5342d]/10 border-[#b5342d]/25 text-[#9a2620]'"
        >
          {{ badge }}
        </span>
      </div>
    </div>

    <!-- Right: Save & Copy Actions -->
    <div class="flex items-center gap-2 shrink-0">
      <button
        type="button"
        class="h-9 px-3.5 rounded-xl border text-xs sm:text-sm font-medium inline-flex items-center gap-1.5 transition-colors"
        :class="isSaved
          ? isDark
            ? 'bg-[#d9534f]/20 border-[#d9534f]/50 text-[#f4a29e]'
            : 'bg-[#b5342d]/10 border-[#b5342d]/35 text-[#9a2620]'
          : isDark
            ? 'bg-[#17171a] border-white/10 text-stone-300 hover:text-white hover:border-white/25'
            : 'bg-white border-stone-900/[0.09] text-stone-700 hover:text-stone-950 hover:border-stone-900/25'"
        @click="emit('toggle-save')"
      >
        <AppIcon name="heart" :size="14" :filled="isSaved" />
        <span>{{ isSaved ? '已收藏' : '收藏此日' }}</span>
      </button>

      <button
        type="button"
        class="h-9 px-3.5 rounded-xl border text-xs sm:text-sm font-medium inline-flex items-center gap-1.5 transition-colors"
        :class="isDark
          ? 'bg-[#17171a] border-white/10 text-stone-300 hover:text-white hover:border-white/25'
          : 'bg-white border-stone-900/[0.09] text-stone-700 hover:text-stone-950 hover:border-stone-900/25'"
        @click="handleCopyAll"
      >
        <AppIcon :name="copied ? 'check' : 'copy'" :size="14" />
        <span>{{ copied ? '已复制' : '复制日签' }}</span>
      </button>
    </div>
  </section>
</template>
