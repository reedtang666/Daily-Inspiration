<script setup>
import { onMounted, shallowRef, watch } from 'vue'
import { useTheme } from './composables/useTheme'
import { useFavorites } from './composables/useFavorites'
import { useInspiration } from './composables/useInspiration'
import AppHeader from './components/AppHeader.vue'
import DateNavigator from './components/DateNavigator.vue'
import DailyJournal from './components/DailyJournal.vue'
import ArchiveExplorer from './components/ArchiveExplorer.vue'
import InsightsDashboard from './components/InsightsDashboard.vue'
import AppIcon from './components/AppIcon.vue'

const baseUrl = import.meta.env.BASE_URL
const currentYear = new Date().getFullYear()

const { isDark, toggle: toggleDark } = useTheme()
const { savedSet, count: savedCount, isSaved, toggleSaved } = useFavorites()
const {
  dates,
  stats,
  insights,
  currentDate,
  currentRecord,
  currentCalendar,
  loading,
  loadingArchive,
  error,
  hasOlder,
  hasNewer,
  allRecords,
  initialize,
  selectDate,
  goOlder,
  goNewer,
  pickRandomDate,
  loadAllMonths,
} = useInspiration()

const activeView = shallowRef('daily') // 'daily' | 'archive' | 'insights'
const archiveQuery = shallowRef('')
const archiveDynasty = shallowRef('')
const lightbox = shallowRef(null)

watch(activeView, (view) => {
  if (view === 'archive') {
    loadAllMonths()
  }
})

watch(lightbox, (val) => {
  document.body.style.overflow = val ? 'hidden' : ''
})

async function handleOpenDate(dateStr) {
  activeView.value = 'daily'
  await selectDate(dateStr)
  window.scrollTo({ top: 0, behavior: 'smooth' })
}

async function handleRandom() {
  activeView.value = 'daily'
  await pickRandomDate()
}

function handleFilterPoet(poetName) {
  archiveDynasty.value = ''
  archiveQuery.value = poetName
  activeView.value = 'archive'
}

function handleFilterDynasty(dynasty) {
  archiveQuery.value = ''
  archiveDynasty.value = dynasty
  activeView.value = 'archive'
}

async function copyFullDay() {
  const rec = currentRecord.value
  if (!rec) return
  const cal = currentCalendar.value
  const parts = [`🗓️ ${rec.date} ${cal.weekday} · ${cal.lunar_text}`]
  if (rec.quote) {
    parts.push(`\n📚 每日一句\n${rec.quote.english}\n${rec.quote.chinese}`)
  }
  if (rec.hitokoto) {
    const src = [rec.hitokoto.from_who, rec.hitokoto.from ? `《${rec.hitokoto.from}》` : '']
      .filter(Boolean)
      .join(' · ')
    parts.push(`\n💬 每日一言\n「${rec.hitokoto.content}」${src ? ` —— ${src}` : ''}`)
  }
  if (rec.poem) {
    parts.push(`\n📜 每日诗词\n《${rec.poem.title}》〔${rec.poem.dynasty}〕${rec.poem.author}\n${rec.poem.content}`)
  }
  try {
    await navigator.clipboard.writeText(parts.join('\n'))
  } catch {
    // Ignore clipboard rejection
  }
}

onMounted(() => {
  const params = new URLSearchParams(window.location.search)
  const urlDate = params.get('date') || ''
  const urlView = params.get('view') || ''
  if (urlView === 'archive' || urlView === 'insights') {
    activeView.value = urlView
  }
  initialize(urlDate)
})
</script>

<template>
  <div class="min-h-screen flex flex-col">
    <AppHeader
      :activeView="activeView"
      :totalDays="stats.totalDays"
      :savedCount="savedCount"
      :isDark="isDark"
      @update:view="activeView = $event"
      @random="handleRandom"
      @toggle-dark="toggleDark"
    />

    <main class="flex-1 w-full max-w-[1200px] mx-auto px-4 sm:px-6 py-8">
      <!-- Error State -->
      <div v-if="error && !currentRecord" class="text-center py-24 space-y-3">
        <p class="text-base font-medium">{{ error }}</p>
        <button
          type="button"
          class="px-4 py-2 rounded-xl text-sm font-medium"
          :class="isDark ? 'bg-[#f2efe9] text-stone-950' : 'bg-stone-900 text-white'"
          @click="initialize(currentDate)"
        >
          重试
        </button>
      </div>

      <!-- Daily View -->
      <template v-else-if="activeView === 'daily'">
        <DateNavigator
          :dates="dates"
          :currentDate="currentDate"
          :calendar="currentCalendar"
          :hasOlder="hasOlder"
          :hasNewer="hasNewer"
          :isSaved="isSaved(currentDate)"
          :isDark="isDark"
          @select-date="selectDate"
          @older="goOlder"
          @newer="goNewer"
          @toggle-save="toggleSaved(currentDate)"
          @copy-all="copyFullDay"
        />

        <div v-if="loading && !currentRecord" class="space-y-6">
          <div class="aspect-[21/10] rounded-2xl skeleton"></div>
          <div class="grid grid-cols-1 lg:grid-cols-12 gap-6">
            <div class="lg:col-span-7 h-72 rounded-2xl skeleton"></div>
            <div class="lg:col-span-5 h-72 rounded-2xl skeleton"></div>
          </div>
        </div>

        <DailyJournal
          v-else-if="currentRecord"
          :record="currentRecord"
          :isDark="isDark"
          @open-image="lightbox = $event"
        />
      </template>

      <!-- Archive Explorer View -->
      <ArchiveExplorer
        v-else-if="activeView === 'archive'"
        :records="allRecords"
        :loading="loadingArchive"
        :savedSet="savedSet"
        :initialQuery="archiveQuery"
        :initialDynasty="archiveDynasty"
        :isDark="isDark"
        @open-date="handleOpenDate"
        @toggle-save="toggleSaved"
      />

      <!-- Insights Dashboard View -->
      <InsightsDashboard
        v-else
        :stats="stats"
        :insights="insights"
        :dates="dates"
        :isDark="isDark"
        @open-date="handleOpenDate"
        @filter-poet="handleFilterPoet"
        @filter-dynasty="handleFilterDynasty"
      />
    </main>

    <!-- Footer -->
    <footer
      class="mt-12 border-t py-7 text-xs"
      :class="isDark ? 'border-white/[0.08] text-stone-400' : 'border-stone-900/[0.08] text-stone-500'"
    >
      <div class="max-w-[1200px] mx-auto px-4 sm:px-6 flex flex-col sm:flex-row items-center justify-between gap-3">
        <p>© {{ currentYear }} Daily Inspiration · 每日积累，不负时光</p>
        <div class="flex items-center gap-5">
          <a :href="`${baseUrl}data/latest.json`" target="_blank" rel="noopener noreferrer" class="hover:underline underline-offset-4">
            JSON API
          </a>
          <a :href="`${baseUrl}data/feed.xml`" target="_blank" rel="noopener noreferrer" class="hover:underline underline-offset-4">
            RSS 订阅
          </a>
          <a href="https://github.com/reedtang666/Daily-Inspiration" target="_blank" rel="noopener noreferrer" class="hover:underline underline-offset-4">
            MIT Open Source
          </a>
        </div>
      </div>
    </footer>

    <!-- Image Lightbox -->
    <Teleport to="body">
      <div
        v-if="lightbox"
        role="dialog"
        aria-modal="true"
        class="fixed inset-0 z-[100] flex items-center justify-center p-4"
      >
        <div class="absolute inset-0 bg-black/90 backdrop-blur-md" @click="lightbox = null"></div>

        <button
          type="button"
          aria-label="关闭大图"
          class="absolute top-4 right-4 z-20 w-10 h-10 rounded-full bg-white/10 hover:bg-white/20 text-white flex items-center justify-center"
          @click="lightbox = null"
        >
          <AppIcon name="x" :size="18" />
        </button>

        <div class="relative z-10 max-w-[92vw] max-h-[82vh] flex flex-col items-center gap-4" @click.stop>
          <img
            :src="lightbox.src"
            :alt="lightbox.title"
            class="max-w-full max-h-[72vh] object-contain rounded-xl shadow-2xl"
          />
          <div class="flex flex-wrap items-center justify-center gap-4 px-5 py-3 rounded-2xl bg-stone-900/90 border border-white/15 text-white">
            <div class="text-center sm:text-left">
              <p class="text-sm font-medium">{{ lightbox.title }}</p>
              <p v-if="lightbox.subtitle" class="text-xs text-stone-400">{{ lightbox.subtitle }}</p>
            </div>
            <a
              v-if="lightbox.downloadUrl"
              :href="lightbox.downloadUrl"
              target="_blank"
              rel="noopener noreferrer"
              class="px-4 py-2 rounded-xl bg-white text-stone-950 hover:bg-stone-200 text-xs font-semibold inline-flex items-center gap-1.5"
            >
              <AppIcon name="download" :size="14" />
              <span>打开原图</span>
            </a>
          </div>
        </div>
      </div>
    </Teleport>
  </div>
</template>
