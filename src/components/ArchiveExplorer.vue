<script setup>
import { computed, shallowRef, watch } from 'vue'
import AppIcon from './AppIcon.vue'

const PAGE_SIZE = 24

const props = defineProps({
  records: { type: Array, required: true },
  loading: { type: Boolean, default: false },
  savedSet: { type: Object, required: true },
  initialQuery: { type: String, default: '' },
  initialDynasty: { type: String, default: '' },
  isDark: { type: Boolean, default: false },
})

const emit = defineEmits(['open-date', 'toggle-save'])

const query = shallowRef(props.initialQuery)
const selectedDynasty = shallowRef(props.initialDynasty)
const quickFilter = shallowRef('all') // 'all' | 'saved' | 'bing'
const visibleLimit = shallowRef(PAGE_SIZE)

watch(
  () => props.initialQuery,
  (val) => {
    query.value = val
  }
)

watch(
  () => props.initialDynasty,
  (val) => {
    selectedDynasty.value = val
  }
)

watch([query, selectedDynasty, quickFilter], () => {
  visibleLimit.value = PAGE_SIZE
})

const DYNASTIES = ['唐代', '宋代', '清代', '魏晋', '元代', '近代']

const filteredRecords = computed(() => {
  const q = query.value.trim().toLowerCase()
  const dyn = selectedDynasty.value

  return props.records.filter((rec) => {
    if (quickFilter.value === 'saved' && !props.savedSet.has(rec.date)) return false
    if (quickFilter.value === 'bing' && !rec.bing?.url_1080p) return false
    if (dyn && rec.poem?.dynasty !== dyn) return false
    if (q) {
      const hay = [
        rec.date,
        rec.lunar,
        rec.poem?.title,
        rec.poem?.author,
        rec.poem?.dynasty,
        rec.poem?.content,
        rec.hitokoto?.content,
        rec.hitokoto?.from,
        rec.hitokoto?.from_who,
        rec.hitokoto?.category,
        rec.quote?.english,
        rec.quote?.chinese,
        rec.bing?.title,
        rec.bing?.story,
      ]
        .filter(Boolean)
        .join(' ')
        .toLowerCase()
      if (!hay.includes(q)) return false
    }
    return true
  })
})

const visibleRecords = computed(() => filteredRecords.value.slice(0, visibleLimit.value))
const hasMore = computed(() => visibleRecords.value.length < filteredRecords.value.length)
</script>

<template>
  <section class="space-y-6">
    <!-- Filter Controls -->
    <div class="space-y-4">
      <div class="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
        <div class="relative flex-1 max-w-xl">
          <AppIcon
            name="search"
            :size="16"
            class="absolute left-3.5 top-1/2 -translate-y-1/2 pointer-events-none opacity-45"
          />
          <input
            v-model="query"
            type="search"
            placeholder="搜索诗词、诗人、每日一句、一言或日期…"
            class="w-full pl-10 pr-9 py-2.5 rounded-xl border text-sm focus:outline-none transition-colors"
            :class="isDark
              ? 'bg-[#17171a] border-white/10 text-stone-100 placeholder:text-stone-500 focus:border-white/30'
              : 'bg-white border-stone-900/10 text-stone-900 placeholder:text-stone-400 focus:border-stone-900/35'"
          />
          <button
            v-if="query"
            type="button"
            aria-label="清空搜索"
            class="absolute right-3 top-1/2 -translate-y-1/2 opacity-60 hover:opacity-100"
            @click="query = ''"
          >
            <AppIcon name="x" :size="14" />
          </button>
        </div>

        <div class="inline-flex items-center gap-1 p-1 rounded-xl border self-start" :class="isDark ? 'bg-[#17171a] border-white/10' : 'bg-white border-stone-900/[0.08]'">
          <button
            v-for="tab in [
              { id: 'all', label: '全部' },
              { id: 'bing', label: '含 4K 壁纸' },
              { id: 'saved', label: '仅收藏' },
            ]"
            :key="tab.id"
            type="button"
            class="px-3 py-1.5 rounded-lg text-xs font-medium transition-colors"
            :class="quickFilter === tab.id
              ? isDark ? 'bg-[#f2efe9] text-stone-950' : 'bg-stone-900 text-white'
              : isDark ? 'text-stone-400 hover:text-white' : 'text-stone-600 hover:text-stone-950'"
            @click="quickFilter = tab.id"
          >
            {{ tab.label }}
          </button>
        </div>
      </div>

      <!-- Dynasty Pills + Count -->
      <div class="flex flex-wrap items-center justify-between gap-3">
        <div class="flex items-center gap-2 overflow-x-auto no-scrollbar pb-0.5">
          <button
            type="button"
            class="px-3 py-1 rounded-full text-xs font-medium border whitespace-nowrap transition-colors"
            :class="!selectedDynasty
              ? isDark ? 'bg-[#f2efe9] border-[#f2efe9] text-stone-950' : 'bg-stone-900 border-stone-900 text-white'
              : isDark ? 'bg-[#17171a] border-white/10 text-stone-400 hover:text-white' : 'bg-white border-stone-900/[0.08] text-stone-600 hover:text-stone-950'"
            @click="selectedDynasty = ''"
          >
            全部朝代
          </button>
          <button
            v-for="dyn in DYNASTIES"
            :key="dyn"
            type="button"
            class="px-3 py-1 rounded-full text-xs font-medium border whitespace-nowrap transition-colors"
            :class="selectedDynasty === dyn
              ? isDark ? 'bg-[#f2efe9] border-[#f2efe9] text-stone-950' : 'bg-stone-900 border-stone-900 text-white'
              : isDark ? 'bg-[#17171a] border-white/10 text-stone-400 hover:text-white' : 'bg-white border-stone-900/[0.08] text-stone-600 hover:text-stone-950'"
            @click="selectedDynasty = selectedDynasty === dyn ? '' : dyn"
          >
            {{ dyn }}
          </button>
        </div>

        <span class="text-xs tabular-nums" :class="isDark ? 'text-stone-400' : 'text-stone-500'">
          <template v-if="loading">正在载入全量归档…</template>
          <template v-else>共 {{ filteredRecords.length }} 天</template>
        </span>
      </div>
    </div>

    <!-- Empty -->
    <div v-if="!loading && visibleRecords.length === 0" class="text-center py-20 space-y-2">
      <p class="text-base font-medium">未找到匹配的灵感记录</p>
      <p class="text-xs" :class="isDark ? 'text-stone-400' : 'text-stone-500'">
        尝试更换关键词或清空朝代筛选
      </p>
    </div>

    <!-- Card Grid -->
    <div v-else class="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-5">
      <article
        v-for="rec in visibleRecords"
        :key="rec.date"
        role="button"
        tabindex="0"
        class="group rounded-2xl border overflow-hidden cursor-pointer flex flex-col justify-between transition-all duration-200 hover:-translate-y-0.5"
        :class="isDark
          ? 'bg-[#17171a] border-white/[0.08] hover:border-white/25'
          : 'bg-white border-stone-900/[0.08] hover:border-stone-900/25 hover:shadow-lg hover:shadow-stone-900/[0.05]'"
        @click="emit('open-date', rec.date)"
        @keydown.enter.prevent="emit('open-date', rec.date)"
      >
        <div>
          <!-- Optional Bing Thumbnail -->
          <div v-if="rec.bing?.url_1080p" class="aspect-[16/9] overflow-hidden bg-stone-900">
            <img
              :src="rec.bing.url_1080p"
              :alt="rec.bing.title"
              loading="lazy"
              decoding="async"
              class="w-full h-full object-cover transition-transform duration-500 group-hover:scale-105"
            />
          </div>

          <div class="p-5 space-y-3">
            <div class="flex items-center justify-between gap-2 text-xs">
              <div class="flex items-center gap-2 min-w-0">
                <span class="font-semibold tabular-nums">{{ rec.date }}</span>
                <span class="truncate" :class="isDark ? 'text-stone-400' : 'text-stone-500'">
                  {{ rec.lunar }}
                </span>
              </div>

              <button
                type="button"
                aria-label="收藏此日"
                class="p-1 rounded-md transition-colors shrink-0"
                :class="savedSet.has(rec.date)
                  ? 'text-[#c83e37]'
                  : isDark ? 'text-stone-500 hover:text-stone-200' : 'text-stone-400 hover:text-stone-800'"
                @click.stop="emit('toggle-save', rec.date)"
              >
                <AppIcon name="heart" :size="14" :filled="savedSet.has(rec.date)" />
              </button>
            </div>

            <!-- Poem Preview -->
            <div v-if="rec.poem" class="space-y-1">
              <h3 class="font-serif text-base font-semibold truncate">
                《{{ rec.poem.title }}》
                <span class="text-xs font-normal" :class="isDark ? 'text-stone-400' : 'text-stone-500'">
                  · {{ rec.poem.author }}
                </span>
              </h3>
              <p class="font-serif text-xs leading-relaxed line-clamp-2" :class="isDark ? 'text-stone-300' : 'text-stone-600'">
                {{ rec.poem.summary || rec.poem.content }}
              </p>
            </div>

            <!-- Hitokoto Preview -->
            <p
              v-if="rec.hitokoto?.content"
              class="text-xs leading-relaxed line-clamp-2 pt-2 border-t"
              :class="isDark ? 'border-white/[0.06] text-stone-400' : 'border-stone-900/[0.06] text-stone-500'"
            >
              「 {{ rec.hitokoto.content }} 」
            </p>
          </div>
        </div>
      </article>
    </div>

    <!-- Load More -->
    <div v-if="hasMore" class="flex justify-center pt-2">
      <button
        type="button"
        class="px-6 py-2.5 rounded-xl border text-sm font-medium transition-colors"
        :class="isDark
          ? 'bg-[#17171a] border-white/10 text-stone-200 hover:border-white/30'
          : 'bg-white border-stone-900/10 text-stone-800 hover:border-stone-900/30'"
        @click="visibleLimit += PAGE_SIZE"
      >
        加载更多（剩余 {{ filteredRecords.length - visibleRecords.length }} 天）
      </button>
    </div>
  </section>
</template>
