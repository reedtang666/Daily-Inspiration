import { computed, readonly, shallowRef } from 'vue'

const DATA_BASE = `${import.meta.env.BASE_URL}data/`
const RAW_DATA_BASE =
  'https://raw.githubusercontent.com/reedtang666/Daily-Inspiration/main/data/'

async function fetchJsonWithFallback(relativePath) {
  try {
    const res = await fetch(`${DATA_BASE}${relativePath}`, { cache: 'no-cache' })
    if (res.ok) return await res.json()
  } catch {
    // Fallback to raw GitHub
  }
  const res = await fetch(`${RAW_DATA_BASE}${relativePath}`, { cache: 'no-cache' })
  if (!res.ok) {
    throw new Error(`Failed to fetch ${relativePath} (HTTP ${res.status})`)
  }
  return await res.json()
}

export function useInspiration() {
  const indexData = shallowRef(null)
  const currentDate = shallowRef('')
  const currentRecord = shallowRef(null)
  const loading = shallowRef(false)
  const loadingArchive = shallowRef(false)
  const error = shallowRef(null)

  const monthCache = new Map()
  const recordCache = new Map()
  const archiveTick = shallowRef(0)

  const dateMetaMap = computed(() => {
    const map = new Map()
    for (const entry of indexData.value?.dates || []) {
      map.set(entry.date, entry)
    }
    return map
  })

  const dates = computed(() => indexData.value?.dates || [])
  const stats = computed(
    () =>
      indexData.value?.stats || {
        totalDays: 0,
        currentStreak: 0,
        longestStreak: 0,
        totalQuotes: 0,
        totalHitokoto: 0,
        totalPoems: 0,
        totalBing: 0,
      }
  )
  const insights = computed(
    () =>
      indexData.value?.insights || {
        topPoets: [],
        dynasties: [],
        categories: [],
      }
  )
  const months = computed(() => (indexData.value?.months || []).map(m => m.month))

  const currentIndex = computed(() =>
    dates.value.findIndex(d => d.date === currentDate.value)
  )
  const hasOlder = computed(
    () => currentIndex.value >= 0 && currentIndex.value < dates.value.length - 1
  )
  const hasNewer = computed(() => currentIndex.value > 0)

  const currentCalendar = computed(() => {
    const meta = dateMetaMap.value.get(currentDate.value)
    if (currentRecord.value?.calendar) return currentRecord.value.calendar
    if (!meta) return { weekday: '', lunar_text: '', solar_term: '', badges: [] }
    return {
      weekday: getWeekdayCN(currentDate.value),
      lunar_text: meta.lunar || '',
      solar_term: meta.solarTerm || '',
      badges: meta.badges || [],
    }
  })

  function getWeekdayCN(dateStr) {
    if (!dateStr) return ''
    const parts = dateStr.split('-').map(Number)
    if (parts.length !== 3) return ''
    const dt = new Date(parts[0], parts[1] - 1, parts[2])
    const names = ['星期日', '星期一', '星期二', '星期三', '星期四', '星期五', '星期六']
    return names[dt.getDay()] || ''
  }

  async function ensureMonthLoaded(yearMonth) {
    if (!yearMonth) return null
    if (monthCache.has(yearMonth)) return monthCache.get(yearMonth)
    const monthPayload = await fetchJsonWithFallback(`${yearMonth}.json`)
    monthCache.set(yearMonth, monthPayload)
    for (const [dt, rec] of Object.entries(monthPayload)) {
      recordCache.set(dt, rec)
    }
    archiveTick.value += 1
    return monthPayload
  }

  async function initialize(initialDate = '') {
    loading.value = true
    error.value = null
    try {
      const [manifest, latest] = await Promise.all([
        fetchJsonWithFallback('index.json'),
        fetchJsonWithFallback('latest.json').catch(() => null),
      ])
      indexData.value = manifest

      if (latest && latest.date) {
        recordCache.set(latest.date, latest)
        archiveTick.value += 1
      }

      const allDates = manifest.dates || []
      if (allDates.length === 0) return

      const target =
        initialDate && allDates.some(d => d.date === initialDate)
          ? initialDate
          : allDates[0].date

      await selectDate(target)
    } catch (err) {
      console.error('Failed to initialize Daily Inspiration:', err)
      error.value = '加载每日灵感数据失败，请刷新重试。'
    } finally {
      loading.value = false
    }
  }

  async function selectDate(dateStr) {
    if (!dateStr) return
    currentDate.value = dateStr
    error.value = null

    let rec = recordCache.get(dateStr)
    if (!rec) {
      loading.value = true
      try {
        await ensureMonthLoaded(dateStr.slice(0, 7))
        rec = recordCache.get(dateStr)
      } catch (err) {
        console.error(`Failed loading month for ${dateStr}:`, err)
        error.value = `加载 ${dateStr} 数据失败。`
      } finally {
        loading.value = false
      }
    }

    currentRecord.value = rec || null
  }

  async function goOlder() {
    if (!hasOlder.value) return
    const target = dates.value[currentIndex.value + 1]
    if (target) await selectDate(target.date)
  }

  async function goNewer() {
    if (!hasNewer.value) return
    const target = dates.value[currentIndex.value - 1]
    if (target) await selectDate(target.date)
  }

  async function pickRandomDate() {
    const list = dates.value
    if (list.length === 0) return
    const pool = list.length > 1 ? list.filter(d => d.date !== currentDate.value) : list
    const chosen = pool[Math.floor(Math.random() * pool.length)]
    if (chosen) await selectDate(chosen.date)
  }

  async function loadAllMonths() {
    const missing = months.value.filter(m => !monthCache.has(m))
    if (missing.length === 0) return
    loadingArchive.value = true
    try {
      await Promise.all(missing.map(m => ensureMonthLoaded(m).catch(() => null)))
    } finally {
      loadingArchive.value = false
    }
  }

  const allRecords = computed(() => {
    void archiveTick.value
    const list = []
    for (const entry of dates.value) {
      const rec = recordCache.get(entry.date)
      if (!rec) continue
      list.push({
        ...rec,
        lunar: entry.lunar || '',
        solarTerm: entry.solarTerm || '',
        badges: entry.badges || [],
      })
    }
    return list
  })

  return {
    dates,
    stats,
    insights,
    currentDate: readonly(currentDate),
    currentRecord: readonly(currentRecord),
    currentCalendar,
    loading: readonly(loading),
    loadingArchive: readonly(loadingArchive),
    error: readonly(error),
    hasOlder,
    hasNewer,
    allRecords,
    initialize,
    selectDate,
    goOlder,
    goNewer,
    pickRandomDate,
    loadAllMonths,
  }
}
