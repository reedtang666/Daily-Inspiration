<script setup>
defineProps({
  size: {
    type: [Number, String],
    default: 36,
  },
})
</script>

<template>
  <svg
    xmlns="http://www.w3.org/2000/svg"
    :width="size"
    :height="size"
    viewBox="0 0 64 64"
    fill="none"
    aria-hidden="true"
  >
    <defs>
      <linearGradient id="di-ink-bg" x1="0" y1="0" x2="64" y2="64" gradientUnits="userSpaceOnUse">
        <stop offset="0%" stop-color="#1E1C1A" />
        <stop offset="100%" stop-color="#0F0E0D" />
      </linearGradient>
    </defs>
    <rect width="64" height="64" rx="15" fill="url(#di-ink-bg)" />
    <rect x="1" y="1" width="62" height="62" rx="14" stroke="#F5F2EB" stroke-opacity="0.16" stroke-width="1.6" />
    <rect x="13" y="15" width="38" height="36" rx="6" stroke="#F5F2EB" stroke-width="2.4" />
    <path d="M23 11.5V18M41 11.5V18" stroke="#F5F2EB" stroke-width="2.4" stroke-linecap="round" />
    <line x1="14" y1="25" x2="50" y2="25" stroke="#F5F2EB" stroke-opacity="0.32" stroke-width="1.6" />
    <line x1="25" y1="31.5" x2="25" y2="43.5" stroke="#F5F2EB" stroke-width="2.4" stroke-linecap="round" />
    <line x1="33" y1="31.5" x2="33" y2="41" stroke="#F5F2EB" stroke-opacity="0.7" stroke-width="2.4" stroke-linecap="round" />
    <rect x="39" y="34" width="6" height="9" rx="1.6" fill="#C83E37" />
  </svg>
</template>
