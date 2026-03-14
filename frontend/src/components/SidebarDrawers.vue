<script setup>
defineProps({
  activeTab: {
    type: String,
    default: 'hierarchy',
  },
})

const emit = defineEmits(['select-tab'])

const tabs = [
  { key: 'hierarchy', label: 'Hierarchy' },
  { key: 'favorites', label: 'Favorites' },
  { key: 'recents', label: 'Recents' },
]

function selectTab(tabKey) {
  emit('select-tab', String(tabKey || 'hierarchy'))
}
</script>

<template>
  <div class="sidebar-drawers">
    <button
      v-for="tab in tabs"
      :key="tab.key"
      type="button"
      class="topbar-mini-menu-trigger"
      :class="{ active: activeTab === tab.key }"
      :aria-pressed="activeTab === tab.key ? 'true' : 'false'"
      :aria-label="tab.label"
      :title="tab.label"
      @click="selectTab(tab.key)"
    >
      <svg v-if="tab.key === 'hierarchy'" class="topbar-icon-glyph" viewBox="0 0 24 24" aria-hidden="true" focusable="false">
        <rect x="3.5" y="4" width="6.2" height="4.5" rx="1" fill="none" stroke="currentColor" stroke-width="1.5" />
        <rect x="14.3" y="4" width="6.2" height="4.5" rx="1" fill="none" stroke="currentColor" stroke-width="1.5" />
        <rect x="8.9" y="15.5" width="6.2" height="4.5" rx="1" fill="none" stroke="currentColor" stroke-width="1.5" />
        <path d="M6.6 8.5v3h10.8v-3" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" />
        <path d="M12 11.5v4" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" />
      </svg>
      <svg v-else-if="tab.key === 'favorites'" class="topbar-icon-glyph" viewBox="0 0 24 24" aria-hidden="true" focusable="false">
        <path d="M12 3.8l2.5 5.1 5.6.8-4 3.9.9 5.5-5-2.6-5 2.6.9-5.5-4-3.9 5.6-.8z" fill="currentColor" />
      </svg>
      <svg v-else class="topbar-icon-glyph" viewBox="0 0 24 24" aria-hidden="true" focusable="false">
        <path d="M12 6.5a5.5 5.5 0 1 1-3.9 1.6" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" />
        <path d="M4.8 6.2h3.8v3.8" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round" />
        <path d="M12 9v3.2l2.1 1.3" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round" />
      </svg>
    </button>
  </div>
</template>
