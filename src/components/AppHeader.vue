<script setup>
import AppIcon from './AppIcon.vue'
import BrandLogo from './BrandLogo.vue'

const baseUrl = import.meta.env.BASE_URL

defineProps({
  activeView: { type: String, required: true },
  totalDays: { type: Number, default: 0 },
  savedCount: { type: Number, default: 0 },
  isDark: { type: Boolean, default: false },
})

const emit = defineEmits(['update:view', 'random', 'toggle-dark'])

const NAV_ITEMS = [
  { id: 'daily', label: '今日', icon: 'calendar' },
  { id: 'archive', label: '归档', icon: 'compass' },
  { id: 'insights', label: '洞察', icon: 'bar-chart' },
]
</script>

<template>
  <header
    class="sticky top-0 z-40 border-b backdrop-blur-md transition-colors duration-200"
    :class="isDark
      ? 'bg-[#101012]/88 border-white/[0.08]'
      : 'bg-[#f7f5f0]/88 border-stone-900/[0.08]'"
  >
    <div class="max-w-[1200px] mx-auto px-4 sm:px-6 h-16 flex items-center justify-between gap-3">
      <!-- Brand -->
      <button
        type="button"
        class="flex items-center gap-3 text-left group focus:outline-none"
        @click="emit('update:view', 'daily')"
      >
        <BrandLogo
          :size="36"
          class="shrink-0 rounded-[9px] transition-transform duration-200 group-hover:scale-105"
        />
        <div class="leading-tight">
          <span class="block text-[15px] font-semibold tracking-[-0.02em]">
            每日灵感
          </span>
          <span
            v-if="totalDays > 0"
            class="hidden sm:block text-[11px] tabular-nums"
            :class="isDark ? 'text-stone-400' : 'text-stone-500'"
          >
            Daily Inspiration · 已沉淀 {{ totalDays }} 天
          </span>
        </div>
      </button>

      <!-- View Switcher -->
      <nav
        aria-label="主导航"
        class="flex items-center p-1 rounded-full border"
        :class="isDark
          ? 'bg-[#17171a] border-white/10'
          : 'bg-white border-stone-900/[0.08]'"
      >
        <button
          v-for="item in NAV_ITEMS"
          :key="item.id"
          type="button"
          class="px-3.5 py-1.5 rounded-full text-xs sm:text-sm font-medium transition-colors duration-150 flex items-center gap-1.5"
          :class="activeView === item.id
            ? isDark
              ? 'bg-[#f2efe9] text-stone-950'
              : 'bg-stone-900 text-[#f7f5f0]'
            : isDark
              ? 'text-stone-400 hover:text-stone-100'
              : 'text-stone-600 hover:text-stone-950'"
          @click="emit('update:view', item.id)"
        >
          <AppIcon :name="item.icon" :size="14" />
          <span>{{ item.label }}</span>
        </button>
      </nav>

      <!-- Utility Actions -->
      <div class="flex items-center gap-1.5 sm:gap-2">
        <button
          type="button"
          title="随机抽一签"
          class="px-3 py-2 rounded-xl text-xs sm:text-sm font-medium border flex items-center gap-1.5 transition-colors duration-150"
          :class="isDark
            ? 'bg-[#17171a] border-white/10 text-stone-200 hover:border-white/30 hover:text-white'
            : 'bg-white border-stone-900/[0.09] text-stone-700 hover:border-stone-900/30 hover:text-stone-950'"
          @click="emit('random')"
        >
          <AppIcon name="shuffle" :size="14" />
          <span class="hidden md:inline">抽一签</span>
        </button>

        <a
          :href="`${baseUrl}data/feed.xml`"
          target="_blank"
          rel="noopener noreferrer"
          title="RSS 订阅"
          aria-label="RSS 订阅"
          class="w-9 h-9 rounded-xl flex items-center justify-center border transition-colors"
          :class="isDark
            ? 'bg-[#17171a] border-white/10 text-stone-300 hover:text-white hover:border-white/25'
            : 'bg-white border-stone-900/[0.09] text-stone-600 hover:text-stone-950 hover:border-stone-900/25'"
        >
          <AppIcon name="rss" :size="15" />
        </a>

        <button
          type="button"
          :title="isDark ? '切换宣纸浅色' : '切换松烟暗色'"
          :aria-label="isDark ? '切换浅色模式' : '切换深色模式'"
          class="w-9 h-9 rounded-xl flex items-center justify-center border transition-colors"
          :class="isDark
            ? 'bg-[#17171a] border-white/10 text-stone-200 hover:text-white hover:border-white/25'
            : 'bg-white border-stone-900/[0.09] text-stone-700 hover:text-stone-950 hover:border-stone-900/25'"
          @click="emit('toggle-dark')"
        >
          <AppIcon :name="isDark ? 'sun' : 'moon'" :size="16" />
        </button>

        <a
          href="https://github.com/reedtang666/Daily-Inspiration"
          target="_blank"
          rel="noopener noreferrer"
          aria-label="GitHub 仓库"
          class="w-9 h-9 sm:w-auto sm:px-3.5 rounded-xl flex items-center justify-center gap-1.5 text-sm font-medium transition-colors"
          :class="isDark
            ? 'bg-[#f2efe9] text-stone-950 hover:bg-white'
            : 'bg-stone-900 text-[#f7f5f0] hover:bg-stone-800'"
        >
          <AppIcon name="github" :size="15" />
          <span class="hidden sm:inline">GitHub</span>
        </a>
      </div>
    </div>
  </header>
</template>
