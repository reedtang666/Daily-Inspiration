import { onMounted, readonly, shallowRef } from 'vue'

const STORAGE_KEY = 'daily-inspiration-theme'

export function useTheme() {
  const isDark = shallowRef(false)

  function apply(dark) {
    document.documentElement.classList.toggle('dark', dark)
  }

  function toggle() {
    isDark.value = !isDark.value
    apply(isDark.value)
    try {
      localStorage.setItem(STORAGE_KEY, isDark.value ? 'dark' : 'light')
    } catch {
      // Ignore storage errors
    }
  }

  onMounted(() => {
    let saved = null
    try {
      saved = localStorage.getItem(STORAGE_KEY)
    } catch {
      saved = null
    }
    isDark.value =
      saved === 'dark' ||
      (saved === null && window.matchMedia('(prefers-color-scheme: dark)').matches)
    apply(isDark.value)
  })

  return {
    isDark: readonly(isDark),
    toggle,
  }
}
