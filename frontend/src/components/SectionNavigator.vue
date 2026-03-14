<script setup>
import { Tooltip } from 'bootstrap'
import { computed, nextTick, onBeforeUnmount, ref, watch } from 'vue'
import { useRouter } from 'vue-router'
import { useRoute } from 'vue-router'
import SidebarDrawers from './SidebarDrawers.vue'
import { favoriteEntries, recentEntries } from '../lib/navigationState'
import { activeWorkspace, workspaceConfig, syncWorkspaceFromDomain } from '../lib/workspaceNav'

const props = defineProps({
  collapsed: {
    type: Boolean,
    default: false,
  },
})

defineEmits(['toggle'])

const route = useRoute()
const router = useRouter()

watch(
  () => route.meta.domain,
  (domain) => {
    syncWorkspaceFromDomain(domain)
  },
  { immediate: true },
)

const activeWorkspaceModel = computed(() => workspaceConfig[activeWorkspace.value] || { namespaces: [] })
const collapsedActiveTab = ref('hierarchy')
const collapsedTabButtons = ref([])
const sidebarActiveTab = ref('hierarchy')

const collapsedTabs = [
  { key: 'hierarchy', label: 'Hierarchy', icon: '🗂️' },
  { key: 'favorites', label: 'Favorites', icon: '★' },
  { key: 'recents', label: 'Recents', icon: '🕘' },
]

const topBarFavorites = computed(() => favoriteEntries.value.slice(0, 20))
const topBarRecents = computed(() => recentEntries.value.slice(0, 20))

function pathMatches(candidate) {
  if (!candidate) {
    return false
  }

  return route.path === candidate || route.path.startsWith(`${candidate}/`)
}

function selectCollapsedTab(tabKey) {
  collapsedActiveTab.value = String(tabKey || 'hierarchy')
}

function selectSidebarTab(tabKey) {
  sidebarActiveTab.value = String(tabKey || 'hierarchy')
}

function onCollapsedTabsKeydown(event) {
  const currentIndex = collapsedTabs.findIndex((tab) => tab.key === collapsedActiveTab.value)
  if (currentIndex < 0) {
    return
  }

  let nextIndex = currentIndex

  if (event.key === 'ArrowRight') {
    nextIndex = (currentIndex + 1) % collapsedTabs.length
  } else if (event.key === 'ArrowLeft') {
    nextIndex = (currentIndex - 1 + collapsedTabs.length) % collapsedTabs.length
  } else if (event.key === 'Home') {
    nextIndex = 0
  } else if (event.key === 'End') {
    nextIndex = collapsedTabs.length - 1
  } else {
    return
  }

  event.preventDefault()
  const tab = collapsedTabs[nextIndex]
  if (!tab) {
    return
  }

  collapsedActiveTab.value = tab.key
  nextTick(() => {
    collapsedTabButtons.value[nextIndex]?.focus()
  })
}

watch(
  () => props.collapsed,
  (isCollapsed) => {
    if (isCollapsed && !collapsedTabs.some((tab) => tab.key === collapsedActiveTab.value)) {
      collapsedActiveTab.value = 'hierarchy'
    }
  },
  { immediate: true },
)

const normalizedNamespaces = computed(() => {
  return (activeWorkspaceModel.value.namespaces || [])
    .map((item, index) => {
      const to = String(item?.to || item?.resources?.[0]?.to || '')
      if (!to) {
        return null
      }

      const resources = Array.isArray(item?.resources)
        ? item.resources
          .map((resource, resourceIndex) => {
            const resourceTo = String(resource?.to || '')
            if (!resourceTo) {
              return null
            }

            const existingViews = Array.isArray(resource?.views)
              ? resource.views
                .map((view, viewIndex) => {
                  const viewTo = String(view?.to || '')
                  if (!viewTo) {
                    return null
                  }

                  return {
                    key: view?.key || `${resource?.key || resourceIndex}-view-${viewIndex}`,
                    label: String(view?.label || 'View'),
                    to: viewTo,
                  }
                })
                .filter(Boolean)
              : []

            const hasListAll = existingViews.some((view) => String(view?.label || '').toLowerCase() === 'list all')
            const listLikeViewIndex = existingViews.findIndex((view) => view.to === resourceTo || String(view?.label || '').toLowerCase().includes('list'))

            let views = existingViews
            if (hasListAll) {
              views = existingViews
            } else if (listLikeViewIndex >= 0) {
              views = existingViews.map((view, idx) => {
                if (idx !== listLikeViewIndex) {
                  return view
                }
                return {
                  ...view,
                  label: 'List All',
                }
              })
            } else {
              views = [
                {
                  key: `${resource?.key || resourceIndex}-list-all`,
                  label: 'List All',
                  to: resourceTo,
                },
                ...existingViews,
              ]
            }

            return {
              key: resource?.key || `${item?.key || index}-resource-${resourceIndex}`,
              label: String(resource?.label || 'Resource'),
              icon: String(resource?.icon || '•'),
              to: resourceTo,
              views,
            }
          })
          .filter(Boolean)
        : []

      return {
        key: item?.key || `${item?.label || 'namespace'}-${index}`,
        label: String(item?.label || 'Workspace'),
        icon: String(item?.icon || '🧭'),
        to,
        resources,
      }
    })
    .filter(Boolean)
})
const sectionNavRef = ref(null)
const expandedSectionKey = ref('')
const expandedResourceKey = ref('')
let tooltipInstances = []

function disposeTooltips() {
  tooltipInstances.forEach((instance) => instance.dispose())
  tooltipInstances = []
}

function syncTooltips() {
  disposeTooltips()

  if (!props.collapsed || !sectionNavRef.value) {
    return
  }

  const tooltipElements = sectionNavRef.value.querySelectorAll('[data-bs-toggle="tooltip"]')
  tooltipInstances = Array.from(tooltipElements).map(
    (element) => Tooltip.getOrCreateInstance(element, { container: 'body', trigger: 'hover focus' }),
  )
}

watch(
  () => props.collapsed,
  () => {
    nextTick(syncTooltips)
  },
  { immediate: true },
)

watch(
  () => route.fullPath,
  () => {
    nextTick(syncTooltips)
  },
)

onBeforeUnmount(() => {
  disposeTooltips()
})

function namespaceIsActive(item) {
  if (pathMatches(item?.to)) {
    return true
  }

  return (item?.resources || []).some((resource) => pathMatches(resource?.to))
}

function syncExpandedStateFromRoute() {
  const activeSection = normalizedNamespaces.value.find((item) => namespaceIsActive(item))
  expandedSectionKey.value = activeSection?.key || ''

  if (!activeSection) {
    expandedResourceKey.value = ''
    return
  }

  const activeResource = (activeSection.resources || []).find((resource) => {
    if (pathMatches(resource?.to)) {
      return true
    }
    return (resource?.views || []).some((view) => pathMatches(view?.to))
  })

  expandedResourceKey.value = activeResource?.key || ''
}

function toggleSection(item) {
  if (!item?.resources?.length) {
    return
  }

  if (expandedSectionKey.value === item.key) {
    expandedSectionKey.value = ''
    expandedResourceKey.value = ''
    return
  }

  expandedSectionKey.value = item.key
  expandedResourceKey.value = ''
}

async function toggleResource(item, resource) {
  if (!resource) {
    return
  }

  expandedSectionKey.value = item.key

  const isClosing = expandedResourceKey.value === resource.key
  expandedResourceKey.value = isClosing ? '' : resource.key

  if (resource?.to && route.path !== resource.to) {
    await router.push(resource.to)
  }
}

watch(
  () => route.fullPath,
  () => {
    syncExpandedStateFromRoute()
    nextTick(syncTooltips)
  },
  { immediate: true },
)
</script>

<template>
  <div ref="sectionNavRef" class="section-nav-body pane-body">
    <SidebarDrawers
      v-if="!collapsed"
      :active-tab="sidebarActiveTab"
      @select-tab="selectSidebarTab"
    />

    <div v-if="collapsed" class="section-collapsed-tabs-wrap">
      <div class="section-collapsed-tabs" role="tablist" aria-label="Collapsed navigation tabs" @keydown="onCollapsedTabsKeydown">
        <button
          v-for="(tab, index) in collapsedTabs"
          :key="tab.key"
          :ref="(element) => { collapsedTabButtons[index] = element }"
          type="button"
          class="section-collapsed-tab"
          :class="{ active: collapsedActiveTab === tab.key }"
          role="tab"
          :aria-selected="collapsedActiveTab === tab.key ? 'true' : 'false'"
          :aria-controls="`collapsed-tab-panel-${tab.key}`"
          :tabindex="collapsedActiveTab === tab.key ? 0 : -1"
          :data-bs-toggle="'tooltip'"
          :data-bs-title="tab.label"
          data-bs-placement="right"
          @click="selectCollapsedTab(tab.key)"
        >
          <span class="section-collapsed-tab-icon" aria-hidden="true">{{ tab.icon }}</span>
        </button>
      </div>

      <div class="section-collapsed-pane" :id="`collapsed-tab-panel-${collapsedActiveTab}`" role="tabpanel">
        <template v-if="collapsedActiveTab === 'favorites'">
          <p class="section-collapsed-pane-title">Favorites</p>
          <ul v-if="topBarFavorites.length" class="section-list pane-list">
            <li v-for="favorite in topBarFavorites" :key="favorite.id">
              <RouterLink class="section-link pane-link" :to="favorite.to">{{ favorite.label }}</RouterLink>
            </li>
          </ul>
          <p v-else class="meta">No favorites yet.</p>
        </template>

        <template v-else-if="collapsedActiveTab === 'recents'">
          <p class="section-collapsed-pane-title">Recents</p>
          <ul v-if="topBarRecents.length" class="section-list pane-list">
            <li v-for="recent in topBarRecents" :key="recent.id">
              <RouterLink class="section-link pane-link" :to="recent.to">{{ recent.label }}</RouterLink>
            </li>
          </ul>
          <p v-else class="meta">No recents yet.</p>
        </template>

        <template v-else>
          <p class="section-collapsed-pane-title">Hierarchy</p>
          <ul class="section-list pane-list">
            <li v-for="item in normalizedNamespaces" :key="item.key">
              <div class="section-entry-row">
                <RouterLink class="section-link pane-link" :to="item.to">
                  <span class="section-icon pane-icon" aria-hidden="true">{{ item.icon }}</span>
                  <span>{{ item.label }}</span>
                </RouterLink>

                <button
                  v-if="item.resources.length"
                  type="button"
                  class="section-expand-btn"
                  :aria-label="expandedSectionKey === item.key ? `Collapse ${item.label}` : `Expand ${item.label}`"
                  :aria-expanded="String(expandedSectionKey === item.key)"
                  @click="toggleSection(item)"
                >
                  {{ expandedSectionKey === item.key ? '▾' : '▸' }}
                </button>
              </div>

              <ul
                v-if="item.resources.length && expandedSectionKey === item.key"
                class="section-sub-list pane-list"
              >
                <li v-for="resource in item.resources" :key="resource.key">
                  <button
                    type="button"
                    class="section-link pane-link section-sub-link"
                    :class="{ 'router-link-active': pathMatches(resource.to) }"
                    @click="toggleResource(item, resource)"
                  >
                    <span class="section-icon pane-icon" aria-hidden="true">{{ resource.icon }}</span>
                    <span>{{ resource.label }}</span>
                  </button>

                  <ul
                    v-if="expandedResourceKey === resource.key"
                    class="section-l4-list pane-list"
                  >
                    <li v-for="view in resource.views" :key="view.key">
                      <RouterLink
                        class="section-link pane-link section-l4-link"
                        :to="view.to"
                      >
                        <span>{{ view.label }}</span>
                      </RouterLink>
                    </li>
                  </ul>
                </li>
              </ul>
            </li>
          </ul>
        </template>
      </div>
    </div>

    <template v-else>
      <div class="section-folder-body">
        <ul v-if="sidebarActiveTab === 'favorites'" class="section-list pane-list pane-scroll-body">
          <li v-for="favorite in topBarFavorites" :key="favorite.id">
            <RouterLink class="section-link pane-link" :to="favorite.to">{{ favorite.label }}</RouterLink>
          </li>
        </ul>

        <ul v-else-if="sidebarActiveTab === 'recents'" class="section-list pane-list pane-scroll-body">
          <li v-for="recent in topBarRecents" :key="recent.id">
            <RouterLink class="section-link pane-link" :to="recent.to">{{ recent.label }}</RouterLink>
          </li>
        </ul>

        <ul v-else class="section-list pane-list pane-scroll-body">
          <li v-for="item in normalizedNamespaces" :key="item.key">
            <div class="section-entry-row">
              <RouterLink
                class="section-link pane-link"
                :to="item.to"
                :data-bs-toggle="collapsed ? 'tooltip' : null"
                :data-bs-title="collapsed ? item.label : null"
                :data-bs-placement="collapsed ? 'right' : null"
              >
                <span class="section-icon pane-icon" aria-hidden="true">{{ item.icon }}</span>
                <span v-if="!collapsed">{{ item.label }}</span>
              </RouterLink>

              <button
                v-if="!collapsed && item.resources.length"
                type="button"
                class="section-expand-btn"
                :aria-label="expandedSectionKey === item.key ? `Collapse ${item.label}` : `Expand ${item.label}`"
                :aria-expanded="String(expandedSectionKey === item.key)"
                @click="toggleSection(item)"
              >
                {{ expandedSectionKey === item.key ? '▾' : '▸' }}
              </button>
            </div>

            <ul
              v-if="!collapsed && item.resources.length && expandedSectionKey === item.key"
              class="section-sub-list pane-list"
            >
              <li v-for="resource in item.resources" :key="resource.key">
                <button
                  type="button"
                  class="section-link pane-link section-sub-link"
                  :class="{ 'router-link-active': pathMatches(resource.to) }"
                  @click="toggleResource(item, resource)"
                >
                  <span class="section-icon pane-icon" aria-hidden="true">{{ resource.icon }}</span>
                  <span>{{ resource.label }}</span>
                </button>

                <ul
                  v-if="expandedResourceKey === resource.key"
                  class="section-l4-list pane-list"
                >
                  <li v-for="view in resource.views" :key="view.key">
                    <RouterLink
                      class="section-link pane-link section-l4-link"
                      :to="view.to"
                    >
                      <span>{{ view.label }}</span>
                    </RouterLink>
                  </li>
                </ul>
              </li>
            </ul>
          </li>
        </ul>

        <p v-if="sidebarActiveTab === 'favorites' && !topBarFavorites.length" class="meta pane-scroll-body">No favorites yet.</p>
        <p v-if="sidebarActiveTab === 'recents' && !topBarRecents.length" class="meta pane-scroll-body">No recents yet.</p>
      </div>
    </template>

    <button
      type="button"
      class="pane-bottom-toggle pane-toggle"
      :aria-label="collapsed ? 'Expand navigation pane' : 'Collapse navigation pane'"
      @click="$emit('toggle')"
    >
      <svg
        class="pane-toggle-icon"
        :class="collapsed ? 'is-expand is-left' : 'is-collapse is-left'"
        viewBox="0 0 16 16"
        aria-hidden="true"
      >
        <rect x="1.5" y="2" width="13" height="12" rx="1.5" fill="none" stroke="currentColor" stroke-width="1.2" />
        <path d="M5 2V14" stroke="currentColor" stroke-width="1.2" />
        <path d="M10.5 5.5L7.5 8L10.5 10.5" fill="none" stroke="currentColor" stroke-width="1.2" stroke-linecap="round" stroke-linejoin="round" />
      </svg>
      <span v-if="!collapsed">Navigation</span>
    </button>
  </div>
</template>
