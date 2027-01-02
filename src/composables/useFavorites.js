import { computed, readonly, shallowRef } from 'vue'

const STORAGE_KEY = 'daily-inspiration-saved-dates-v1'

function loadSaved() {
  try {
    const raw = localStorage.getItem(STORAGE_KEY)
    if (!raw) return []
    const parsed = JSON.parse(raw)
    return Array.isArray(parsed) ? parsed : []
  } catch {
    return []
  }
}

function persistSaved(dates) {
  try {
    localStorage.setItem(STORAGE_KEY, JSON.stringify(dates))
  } catch {
    // Ignore storage errors
  }
}

export function useFavorites() {
  const savedDates = shallowRef(loadSaved())
  const savedSet = computed(() => new Set(savedDates.value))
  const count = computed(() => savedDates.value.length)

  function isSaved(dateStr) {
    return Boolean(dateStr && savedSet.value.has(dateStr))
  }

  function toggleSaved(dateStr) {
    if (!dateStr) return false
    if (savedSet.value.has(dateStr)) {
      const next = savedDates.value.filter(d => d !== dateStr)
      savedDates.value = next
      persistSaved(next)
      return false
    }
    const next = [dateStr, ...savedDates.value]
    savedDates.value = next
    persistSaved(next)
    return true
  }

  return {
    savedDates: readonly(savedDates),
    savedSet,
    count,
    isSaved,
    toggleSaved,
  }
}
