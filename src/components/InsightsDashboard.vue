<script setup>
import { computed } from 'vue'

const props = defineProps({
  stats: { type: Object, required: true },
  insights: { type: Object, required: true },
  dates: { type: Array, required: true },
  isDark: { type: Boolean, default: false },
})

const emit = defineEmits(['open-date', 'filter-poet', 'filter-dynasty'])

const dateLookup = computed(() => {
  const map = new Map()
  for (const d of props.dates) map.set(d.date, d)
  return map
})

// Build 53-week (371-day) GitHub-style calendar heatmap ending on latestDate
const heatmapWeeks = computed(() => {
  if (props.dates.length === 0) return []
  const latestStr = props.dates[0].date
  const [y, m, d] = latestStr.split('-').map(Number)
  const endDate = new Date(y, m - 1, d)
  // Align end of grid to Saturday
  const endSaturday = new Date(endDate)
  endSaturday.setDate(endDate.getDate() + (6 - endDate.getDay()))

  const totalDays = 53 * 7
  const startDate = new Date(endSaturday)
  startDate.setDate(endSaturday.getDate() - (totalDays - 1))

  const weeks = []
  for (let w = 0; w < 53; w++) {
    const days = []
    for (let dow = 0; dow < 7; dow++) {
      const cur = new Date(startDate)
      cur.setDate(startDate.getDate() + w * 7 + dow)
      const str = `${cur.getFullYear()}-${String(cur.getMonth() + 1).padStart(2, '0')}-${String(cur.getDate()).padStart(2, '0')}`
      const meta = dateLookup.value.get(str)
      days.push({
        date: str,
        future: cur > endDate,
        entry: meta || null,
        score: meta ? meta.score : 0,
      })
    }
    weeks.push(days)
  }
  return weeks
})

const maxPoetCount = computed(() =>
  Math.max(...(props.insights.topPoets || []).map(p => p.count), 1)
)

const maxDynastyCount = computed(() =>
  Math.max(...(props.insights.dynasties || []).map(d => d.count), 1)
)

function cellClass(cell) {
  if (cell.future) return 'opacity-0 pointer-events-none'
  if (!cell.entry) {
    return props.isDark ? 'bg-white/[0.04]' : 'bg-stone-900/[0.05]'
  }
  if (cell.score >= 4) {
    return 'bg-[#b5342d] dark:bg-[#d9534f]'
  }
  if (cell.score === 3) {
    return props.isDark ? 'bg-[#d9534f]/65' : 'bg-[#b5342d]/65'
  }
  return props.isDark ? 'bg-[#d9534f]/35' : 'bg-[#b5342d]/35'
}
</script>

<template>
  <section class="space-y-8">
    <!-- Top Metrics Strip -->
    <div class="grid grid-cols-2 sm:grid-cols-4 gap-4">
      <div
        v-for="m in [
          { label: '累计打卡', value: `${stats.totalDays} 天`, sub: `最长连续 ${stats.longestStreak} 天` },
          { label: '收录古诗词', value: `${stats.totalPoems} 首`, sub: '唐宋清经典轮转' },
          { label: '每日一句', value: `${stats.totalQuotes} 篇`, sub: '双语含原声朗读' },
          { label: '必应 4K 壁纸', value: `${stats.totalBing} 张`, sub: '1080P / UHD 双源' },
        ]"
        :key="m.label"
        class="rounded-2xl border p-5"
        :class="isDark ? 'bg-[#17171a] border-white/[0.08]' : 'bg-white border-stone-900/[0.08]'"
      >
        <p class="text-xs" :class="isDark ? 'text-stone-400' : 'text-stone-500'">{{ m.label }}</p>
        <p class="mt-2 text-2xl font-semibold tabular-nums tracking-tight">{{ m.value }}</p>
        <p class="mt-1 text-[11px]" :class="isDark ? 'text-stone-500' : 'text-stone-400'">{{ m.sub }}</p>
      </div>
    </div>

    <!-- Contribution Heatmap -->
    <div
      class="rounded-2xl border p-6 space-y-4"
      :class="isDark ? 'bg-[#17171a] border-white/[0.08]' : 'bg-white border-stone-900/[0.08]'"
    >
      <div class="flex flex-wrap items-center justify-between gap-2">
        <div>
          <h2 class="text-base font-semibold">年度灵感打卡热力图</h2>
          <p class="text-xs mt-0.5" :class="isDark ? 'text-stone-400' : 'text-stone-500'">
            点击任意方块即可重温当日日签（深朱砂代表四维满配含必应 4K 壁纸）
          </p>
        </div>

        <div class="flex items-center gap-1.5 text-[11px]" :class="isDark ? 'text-stone-400' : 'text-stone-500'">
          <span>少</span>
          <span class="w-3 h-3 rounded-[3px]" :class="isDark ? 'bg-white/[0.05]' : 'bg-stone-900/[0.06]'"></span>
          <span class="w-3 h-3 rounded-[3px] bg-[#b5342d]/35 dark:bg-[#d9534f]/35"></span>
          <span class="w-3 h-3 rounded-[3px] bg-[#b5342d]/65 dark:bg-[#d9534f]/65"></span>
          <span class="w-3 h-3 rounded-[3px] bg-[#b5342d] dark:bg-[#d9534f]"></span>
          <span>满</span>
        </div>
      </div>

      <div class="overflow-x-auto pb-1">
        <div class="inline-flex gap-[4px]">
          <div v-for="(week, wIdx) in heatmapWeeks" :key="wIdx" class="flex flex-col gap-[4px]">
            <button
              v-for="cell in week"
              :key="cell.date"
              type="button"
              :disabled="!cell.entry"
              :title="cell.entry ? `${cell.date} · ${cell.entry.lunar} (${cell.score}/4 项)` : cell.date"
              class="w-3.5 h-3.5 rounded-[3px] transition-transform hover:scale-125 disabled:hover:scale-100"
              :class="cellClass(cell)"
              @click="cell.entry && emit('open-date', cell.date)"
            ></button>
          </div>
        </div>
      </div>
    </div>

    <!-- Top Poets + Dynasties -->
    <div class="grid grid-cols-1 lg:grid-cols-2 gap-6">
      <!-- Top Poets -->
      <div
        class="rounded-2xl border p-6 space-y-4"
        :class="isDark ? 'bg-[#17171a] border-white/[0.08]' : 'bg-white border-stone-900/[0.08]'"
      >
        <div>
          <h2 class="text-base font-semibold">最常邂逅的诗人</h2>
          <p class="text-xs mt-0.5" :class="isDark ? 'text-stone-400' : 'text-stone-500'">
            点击诗人名查看其全部收录作品
          </p>
        </div>

        <div class="space-y-2.5">
          <button
            v-for="poet in insights.topPoets.slice(0, 10)"
            :key="poet.name"
            type="button"
            class="w-full text-left group flex items-center gap-3"
            @click="emit('filter-poet', poet.name)"
          >
            <span class="w-16 text-sm font-serif truncate group-hover:underline">{{ poet.name }}</span>
            <div class="flex-1 h-2.5 rounded-full overflow-hidden" :class="isDark ? 'bg-white/[0.06]' : 'bg-stone-900/[0.06]'">
              <div
                class="h-full rounded-full transition-all duration-300"
                :class="isDark ? 'bg-[#f2efe9]/80 group-hover:bg-[#d9534f]' : 'bg-stone-800 group-hover:bg-[#b5342d]'"
                :style="{ width: `${(poet.count / maxPoetCount) * 100}%` }"
              ></div>
            </div>
            <span class="w-10 text-right text-xs tabular-nums" :class="isDark ? 'text-stone-400' : 'text-stone-500'">
              {{ poet.count }} 首
            </span>
          </button>
        </div>
      </div>

      <!-- Dynasties + Categories -->
      <div class="space-y-6">
        <div
          class="rounded-2xl border p-6 space-y-4"
          :class="isDark ? 'bg-[#17171a] border-white/[0.08]' : 'bg-white border-stone-900/[0.08]'"
        >
          <h2 class="text-base font-semibold">诗词朝代分布</h2>
          <div class="space-y-2.5">
            <button
              v-for="dyn in insights.dynasties.slice(0, 6)"
              :key="dyn.name"
              type="button"
              class="w-full text-left group flex items-center gap-3"
              @click="emit('filter-dynasty', dyn.name)"
            >
              <span class="w-14 text-xs font-medium group-hover:underline">{{ dyn.name }}</span>
              <div class="flex-1 h-2.5 rounded-full overflow-hidden" :class="isDark ? 'bg-white/[0.06]' : 'bg-stone-900/[0.06]'">
                <div
                  class="h-full rounded-full bg-[#b5342d]/80 dark:bg-[#d9534f]/80"
                  :style="{ width: `${(dyn.count / maxDynastyCount) * 100}%` }"
                ></div>
              </div>
              <span class="w-10 text-right text-xs tabular-nums" :class="isDark ? 'text-stone-400' : 'text-stone-500'">
                {{ dyn.count }}
              </span>
            </button>
          </div>
        </div>

        <div
          class="rounded-2xl border p-6 space-y-3"
          :class="isDark ? 'bg-[#17171a] border-white/[0.08]' : 'bg-white border-stone-900/[0.08]'"
        >
          <h2 class="text-base font-semibold">一言主题分布</h2>
          <div class="flex flex-wrap gap-2">
            <span
              v-for="cat in insights.categories"
              :key="cat.name"
              class="px-3 py-1 rounded-full text-xs tabular-nums border"
              :class="isDark ? 'border-white/10 text-stone-300' : 'border-stone-900/10 text-stone-700'"
            >
              {{ cat.name }} · {{ cat.count }}
            </span>
          </div>
        </div>
      </div>
    </div>
  </section>
</template>
