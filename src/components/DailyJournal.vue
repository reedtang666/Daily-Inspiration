<script setup>
import { computed, shallowRef, watch } from 'vue'
import AppIcon from './AppIcon.vue'
import AudioPlayer from './AudioPlayer.vue'

const props = defineProps({
  record: { type: Object, required: true },
  isDark: { type: Boolean, default: false },
})

const emit = defineEmits(['open-image'])

const expandPoem = shallowRef(false)
const copiedBlock = shallowRef('')

watch(
  () => props.record?.date,
  () => {
    expandPoem.value = false
    copiedBlock.value = ''
  }
)

const poemLines = computed(() => {
  const raw = props.record?.poem?.content || ''
  return raw
    .split('\n')
    .map(l => l.trim())
    .filter(Boolean)
})

const visiblePoemLines = computed(() =>
  expandPoem.value || poemLines.value.length <= 10
    ? poemLines.value
    : poemLines.value.slice(0, 6)
)

const isLongPoem = computed(() => poemLines.value.length > 10)

async function copyText(key, text) {
  if (!text) return
  try {
    await navigator.clipboard.writeText(text)
    copiedBlock.value = key
    setTimeout(() => {
      if (copiedBlock.value === key) copiedBlock.value = ''
    }, 1600)
  } catch {
    // Ignore clipboard rejection
  }
}

function copyPoem() {
  const p = props.record?.poem
  if (!p) return
  copyText('poem', `《${p.title}》〔${p.dynasty}〕${p.author}\n${p.content}`)
}

function copyHitokoto() {
  const h = props.record?.hitokoto
  if (!h) return
  const from = [h.from_who, h.from ? `《${h.from}》` : ''].filter(Boolean).join(' · ')
  copyText('hitokoto', from ? `${h.content} —— ${from}` : h.content)
}

function copyQuote() {
  const q = props.record?.quote
  if (!q) return
  copyText('quote', `${q.english}\n${q.chinese}`)
}
</script>

<template>
  <div class="space-y-6">
    <!-- 1. Bing 4K Wallpaper Hero (when available) -->
    <article
      v-if="record.bing && record.bing.url_1080p"
      class="group relative rounded-2xl overflow-hidden border"
      :class="isDark ? 'border-white/10 bg-[#17171a]' : 'border-stone-900/[0.08] bg-white'"
    >
      <div
        class="relative aspect-[16/9] sm:aspect-[21/10] overflow-hidden cursor-pointer bg-stone-900"
        @click="emit('open-image', { src: record.bing.url_1080p, downloadUrl: record.bing.url_4k || record.bing.url_1080p, title: record.bing.title, subtitle: record.bing.story })"
      >
        <img
          :src="record.bing.url_1080p"
          :alt="record.bing.title"
          class="w-full h-full object-cover transition-transform duration-700 ease-out group-hover:scale-[1.02]"
        />
        <div class="absolute inset-0 bg-gradient-to-t from-black/80 via-black/20 to-transparent"></div>

        <!-- Bottom Overlay Caption -->
        <div class="absolute inset-x-0 bottom-0 p-5 sm:p-7 flex flex-col sm:flex-row sm:items-end justify-between gap-4 text-white">
          <div class="max-w-2xl space-y-1">
            <h2 class="text-xl sm:text-2xl font-semibold tracking-[-0.02em]">
              {{ record.bing.title }}
            </h2>
            <p v-if="record.bing.story" class="text-xs sm:text-sm text-white/85 leading-relaxed">
              {{ record.bing.story }}
            </p>
            <p v-if="record.bing.author" class="text-[11px] text-white/65">
              {{ record.bing.author }}
            </p>
          </div>

          <div class="flex items-center gap-2 shrink-0" @click.stop>
            <a
              :href="record.bing.url_1080p"
              target="_blank"
              rel="noopener noreferrer"
              class="px-3 py-1.5 rounded-lg bg-white/15 hover:bg-white/25 backdrop-blur-md text-xs font-medium text-white transition-colors"
            >
              1080P
            </a>
            <a
              :href="record.bing.url_4k || record.bing.url_1080p"
              target="_blank"
              rel="noopener noreferrer"
              class="px-3.5 py-1.5 rounded-lg bg-white text-stone-950 hover:bg-stone-200 text-xs font-semibold inline-flex items-center gap-1.5 transition-colors"
            >
              <AppIcon name="download" :size="13" />
              <span>4K 原图</span>
            </a>
          </div>
        </div>
      </div>
    </article>

    <!-- 2. Main Editorial Grid: Poetry (Left) + Daily Quote & Hitokoto (Right) -->
    <div class="grid grid-cols-1 lg:grid-cols-12 gap-6 items-start">
      <!-- Poetry Card (7 cols) -->
      <article
        v-if="record.poem"
        class="lg:col-span-7 rounded-2xl border p-6 sm:p-8 flex flex-col justify-between"
        :class="isDark ? 'bg-[#17171a] border-white/[0.08]' : 'bg-white border-stone-900/[0.08]'"
      >
        <div>
          <div class="flex items-center justify-between gap-3 mb-6">
            <div class="flex flex-wrap items-center gap-2">
              <span
                class="text-xs font-medium px-2.5 py-1 rounded-md"
                :class="isDark ? 'bg-white/[0.06] text-stone-300' : 'bg-stone-900/[0.05] text-stone-700'"
              >
                每日诗词
              </span>
              <span
                v-for="tag in record.poem.tags || []"
                :key="tag"
                class="text-xs px-2 py-0.5 rounded-md"
                :class="isDark ? 'text-stone-400 bg-white/[0.04]' : 'text-stone-500 bg-stone-100'"
              >
                #{{ tag }}
              </span>
            </div>

            <button
              type="button"
              class="p-2 rounded-lg transition-colors"
              :class="isDark ? 'text-stone-400 hover:text-white hover:bg-white/10' : 'text-stone-500 hover:text-stone-950 hover:bg-stone-100'"
              title="复制诗词"
              @click="copyPoem"
            >
              <AppIcon :name="copiedBlock === 'poem' ? 'check' : 'copy'" :size="15" />
            </button>
          </div>

          <h2 class="font-serif text-2xl sm:text-3xl font-semibold tracking-wide">
            {{ record.poem.title }}
          </h2>
          <p class="mt-2 text-sm" :class="isDark ? 'text-stone-400' : 'text-stone-500'">
            〔{{ record.poem.dynasty }}〕{{ record.poem.author }}
          </p>

          <!-- Highlighted Line -->
          <div
            v-if="record.poem.summary"
            class="mt-5 px-4 py-3 rounded-xl font-serif text-sm sm:text-base italic"
            :class="isDark
              ? 'bg-[#d9534f]/10 text-[#f3deda]'
              : 'bg-[#f7f5f0] text-stone-800'"
          >
            「 {{ record.poem.summary }} 」
          </div>

          <!-- Poem Body -->
          <div
            class="mt-6 space-y-2.5 font-serif text-base sm:text-lg leading-[1.9] tracking-wide"
            :class="isDark ? 'text-stone-200' : 'text-stone-800'"
          >
            <p v-for="(line, i) in visiblePoemLines" :key="i">
              {{ line }}
            </p>
          </div>

          <button
            v-if="isLongPoem"
            type="button"
            class="mt-5 text-xs font-medium underline underline-offset-4 transition-colors"
            :class="isDark ? 'text-stone-400 hover:text-white' : 'text-stone-600 hover:text-stone-950'"
            @click="expandPoem = !expandPoem"
          >
            {{ expandPoem ? '收起长诗' : `展开余下 ${poemLines.length - 6} 句（全诗共 ${poemLines.length} 句）` }}
          </button>
        </div>
      </article>

      <!-- Right Column (5 cols): Quote + Hitokoto -->
      <div class="lg:col-span-5 space-y-6">
        <!-- Daily English Quote + Audio -->
        <article
          v-if="record.quote"
          class="rounded-2xl border p-6 space-y-4"
          :class="isDark ? 'bg-[#17171a] border-white/[0.08]' : 'bg-white border-stone-900/[0.08]'"
        >
          <div class="flex items-center justify-between">
            <span
              class="text-xs font-medium px-2.5 py-1 rounded-md"
              :class="isDark ? 'bg-white/[0.06] text-stone-300' : 'bg-stone-900/[0.05] text-stone-700'"
            >
              每日一句
            </span>

            <div class="flex items-center gap-1">
              <button
                v-if="record.quote.img_url"
                type="button"
                title="查看高清日签图"
                class="p-2 rounded-lg transition-colors"
                :class="isDark ? 'text-stone-400 hover:text-white hover:bg-white/10' : 'text-stone-500 hover:text-stone-950 hover:bg-stone-100'"
                @click="emit('open-image', { src: record.quote.img_url, downloadUrl: record.quote.img_url, title: `每日一句 (${record.date})`, subtitle: record.quote.chinese })"
              >
                <AppIcon name="image" :size="15" />
              </button>
              <button
                type="button"
                title="复制中英文"
                class="p-2 rounded-lg transition-colors"
                :class="isDark ? 'text-stone-400 hover:text-white hover:bg-white/10' : 'text-stone-500 hover:text-stone-950 hover:bg-stone-100'"
                @click="copyQuote"
              >
                <AppIcon :name="copiedBlock === 'quote' ? 'check' : 'copy'" :size="15" />
              </button>
            </div>
          </div>

          <div class="space-y-2.5">
            <p class="text-base sm:text-lg font-medium leading-relaxed tracking-[-0.01em]">
              {{ record.quote.english }}
            </p>
            <p class="text-sm leading-relaxed" :class="isDark ? 'text-stone-400' : 'text-stone-600'">
              {{ record.quote.chinese }}
            </p>
          </div>

          <AudioPlayer
            v-if="record.quote.tts_url"
            :src="record.quote.tts_url"
            :isDark="isDark"
          />
        </article>

        <!-- Hitokoto Card -->
        <article
          v-if="record.hitokoto"
          class="rounded-2xl border p-6 space-y-4"
          :class="isDark ? 'bg-[#17171a] border-white/[0.08]' : 'bg-white border-stone-900/[0.08]'"
        >
          <div class="flex items-center justify-between">
            <div class="flex items-center gap-2">
              <span
                class="text-xs font-medium px-2.5 py-1 rounded-md"
                :class="isDark ? 'bg-white/[0.06] text-stone-300' : 'bg-stone-900/[0.05] text-stone-700'"
              >
                每日一言
              </span>
              <span
                v-if="record.hitokoto.category"
                class="text-xs px-2 py-0.5 rounded-md"
                :class="isDark ? 'text-stone-400 bg-white/[0.04]' : 'text-stone-500 bg-stone-100'"
              >
                {{ record.hitokoto.category }}
              </span>
            </div>

            <button
              type="button"
              title="复制一言"
              class="p-2 rounded-lg transition-colors"
              :class="isDark ? 'text-stone-400 hover:text-white hover:bg-white/10' : 'text-stone-500 hover:text-stone-950 hover:bg-stone-100'"
              @click="copyHitokoto"
            >
              <AppIcon :name="copiedBlock === 'hitokoto' ? 'check' : 'copy'" :size="15" />
            </button>
          </div>

          <blockquote class="font-serif text-base sm:text-lg leading-relaxed">
            「 {{ record.hitokoto.content }} 」
          </blockquote>

          <p
            v-if="record.hitokoto.from || record.hitokoto.from_who"
            class="text-xs text-right"
            :class="isDark ? 'text-stone-400' : 'text-stone-500'"
          >
            —— {{ [record.hitokoto.from_who, record.hitokoto.from ? `《${record.hitokoto.from}》` : ''].filter(Boolean).join(' · ') }}
          </p>
        </article>
      </div>
    </div>
  </div>
</template>
