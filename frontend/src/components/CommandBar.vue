<script setup>
import { computed, onMounted, onUnmounted, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { commandSurfaceMetrics } from '../lib/commandSurface'
import { getListPathForDomain } from '../lib/workspaceNav'
import { getSupportedViewsForRoute, normalizeViewId, getViewDefinition, RESOURCE_VIEW_DEFINITIONS } from '../lib/resourceViews'
import {
  openGroupDeleteInspector,
  openGroupCreateInspector,
  openGroupEditInspector,
  openGroupMultiEditInspector,
  openTenantDeleteInspector,
  openTenantCreateInspector,
  openTenantEditInspector,
  openTenantMultiEditInspector,
  openUserDeleteInspector,
  openUserCreateInspector,
  openUserEditInspector,
  openUserMultiEditInspector,
} from '../lib/inspectorActions'
import { useDomainPermissions } from '../lib/permissions'

const route = useRoute()
const router = useRouter()
const feedback = ref('')
const actionDrawerOpen = ref(false)
const viewportWidth = ref(typeof window !== 'undefined' ? window.innerWidth : 1440)

const domain = computed(() => route.meta.domain)
const selectedId = computed(() => route.params.id || null)
const showMetrics = computed(() => Number.isFinite(commandSurfaceMetrics.total))
const { canWrite } = useDomainPermissions(domain)
const isCompact = computed(() => viewportWidth.value <= 992)
const isUserDetailRoute = computed(() => /^\/admin\/users\/[^/]+(?:\/.*)?$/.test(route.path) && route.path !== '/admin/users/me')
const isUsersListRoute = computed(() => route.path === '/admin/users')
const isGroupsListRoute = computed(() => route.path === '/admin/groups')
const isTenantsListRoute = computed(() => route.path === '/admin/tenants')
const selectedIds = computed(() => commandSurfaceMetrics.selectedIds || [])
const supportedViews = computed(() => getSupportedViewsForRoute(route))
const activeView = computed(() => normalizeViewId(route.query.view, supportedViews.value))
const activeViewLabel = computed(() => getViewDefinition(activeView.value)?.label || 'Table')
const viewOptions = computed(() => RESOURCE_VIEW_DEFINITIONS.filter((view) => supportedViews.value.includes(view.id)))

const listPath = computed(() => getListPathForDomain(domain.value) || '/')

function syncViewport() {
  viewportWidth.value = window.innerWidth
}

onMounted(() => {
  window.addEventListener('resize', syncViewport)
})

onUnmounted(() => {
  window.removeEventListener('resize', syncViewport)
})

function setFeedback(message) {
  feedback.value = message
  window.setTimeout(() => {
    if (feedback.value === message) {
      feedback.value = ''
    }
  }, 2400)
}

async function setView(viewId) {
  const normalizedView = normalizeViewId(viewId, supportedViews.value)
  await router.replace({
    path: route.path,
    query: {
      ...route.query,
      view: normalizedView,
    },
  })
}

async function openList() {
  await router.push(listPath.value)
}

function handleCreate() {
  if (!canWrite.value) {
    return
  }
  if (isUsersListRoute.value) {
    openUserCreateInspector()
    return
  }

  if (isGroupsListRoute.value) {
    openGroupCreateInspector()
    return
  }

  if (isTenantsListRoute.value) {
    openTenantCreateInspector()
  }
}

function handleEdit() {
  if (!canWrite.value) {
    return
  }

  if (isUsersListRoute.value) {
    if (selectedIds.value.length > 1) {
      openUserMultiEditInspector(selectedIds.value)
      return
    }
    if (selectedIds.value.length === 1) {
      openUserEditInspector(selectedIds.value[0])
      return
    }
  }

  if (isGroupsListRoute.value) {
    if (selectedIds.value.length > 1) {
      openGroupMultiEditInspector(selectedIds.value)
      return
    }
    if (selectedIds.value.length === 1) {
      openGroupEditInspector(selectedIds.value[0])
      return
    }
  }

  if (isTenantsListRoute.value) {
    if (selectedIds.value.length > 1) {
      openTenantMultiEditInspector(selectedIds.value)
      return
    }
    if (selectedIds.value.length === 1) {
      openTenantEditInspector(selectedIds.value[0])
      return
    }
  }
}

function handleDelete() {
  if (!canWrite.value) {
    return
  }

  if (isUsersListRoute.value) {
    if (selectedIds.value.length > 0) {
      openUserDeleteInspector(selectedIds.value)
    }
    return
  }

  if (isGroupsListRoute.value) {
    if (selectedIds.value.length > 0) {
      openGroupDeleteInspector(selectedIds.value)
    }
    return
  }

  if (isTenantsListRoute.value) {
    if (selectedIds.value.length > 0) {
      openTenantDeleteInspector(selectedIds.value)
    }
  }
}

async function refreshPage() {
  await router.replace({
    path: route.path,
    query: {
      ...route.query,
      _refresh: String(Date.now()),
    },
  })
}

function triggerCopyEdit() {
  if (!canWrite.value) {
    return
  }
  if (selectedIds.value.length !== 1) {
    setFeedback('Select exactly one row to copy and edit.')
    return
  }
  setFeedback('Copy + edit is queued for implementation in this domain.')
}

function triggerExportCsv() {
  if (isCompact.value) {
    setFeedback('CSV export is supported on desktop browsers only.')
    return
  }
  setFeedback('CSV export action captured. Wire to domain-specific exporter.')
}

function triggerImportCsv() {
  setFeedback('CSV import action captured. Wire to domain-specific importer.')
}

function triggerExternal(kind) {
  setFeedback(`${kind} action captured. Configure target expression for this resource.`)
}

function triggerGrouped() {
  setFeedback('Grouped action sequence captured. Configure ordered actions in metadata.')
}

const actionCatalog = computed(() => {
  const hasSelection = selectedIds.value.length > 0 || Boolean(selectedId.value)
  const canMutateSelected = canWrite.value && hasSelection

  return {
    navigation: [
      { id: 'open-list', label: 'Open List', visible: !isUserDetailRoute.value, enabled: true, handler: openList },
      { id: 'add-row', label: 'Add Row', visible: !isUserDetailRoute.value, enabled: canWrite.value, handler: handleCreate },
      { id: 'copy-edit', label: 'Copy + Edit', visible: !isUserDetailRoute.value, enabled: canWrite.value, handler: triggerCopyEdit },
      { id: 'export-csv', label: 'Export CSV', visible: true, enabled: true, handler: triggerExportCsv },
      { id: 'import-csv', label: 'Import CSV', visible: true, enabled: canWrite.value, handler: triggerImportCsv },
    ],
    dataChange: [
      { id: 'edit-row', label: 'Edit', visible: true, enabled: canMutateSelected, handler: handleEdit },
      { id: 'delete-row', label: 'Delete', visible: true, enabled: canMutateSelected, handler: handleDelete },
      { id: 'set-columns', label: 'Set Columns', visible: true, enabled: canMutateSelected, handler: () => triggerExternal('Set columns') },
      { id: 'execute-bulk', label: 'Execute Bulk', visible: true, enabled: canMutateSelected, handler: () => triggerExternal('Bulk execute') },
    ],
    external: [
      { id: 'open-website', label: 'Open Website', visible: true, enabled: true, handler: () => triggerExternal('Website') },
      { id: 'start-email', label: 'Start Email', visible: true, enabled: true, handler: () => triggerExternal('Email') },
      { id: 'start-call', label: 'Start Call', visible: true, enabled: true, handler: () => triggerExternal('Phone call') },
      { id: 'start-text', label: 'Start Text', visible: true, enabled: true, handler: () => triggerExternal('Text message') },
    ],
    grouped: [
      { id: 'execute-sequence', label: 'Run Sequence', visible: true, enabled: true, handler: triggerGrouped },
    ],
  }
})

const actionGroups = computed(() => {
  return [
    { key: 'navigation', label: 'Navigation', actions: actionCatalog.value.navigation.filter((action) => action.visible) },
    { key: 'data-change', label: 'Data Change', actions: actionCatalog.value.dataChange.filter((action) => action.visible) },
    { key: 'external', label: 'External', actions: actionCatalog.value.external.filter((action) => action.visible) },
    { key: 'grouped', label: 'Grouped', actions: actionCatalog.value.grouped.filter((action) => action.visible) },
  ]
})

const primaryActions = computed(() => {
  return [
    ...actionCatalog.value.navigation,
    ...actionCatalog.value.dataChange,
  ]
    .filter((action) => action.visible)
    .slice(0, isCompact.value ? 2 : 6)
})

function runAction(action) {
  action.handler()
  actionDrawerOpen.value = false
}
</script>

<template>
  <div class="command-surface action-surface">
    <div class="action-surface-row">
      <div class="action-primary" role="toolbar" aria-label="View action bar">
        <button
          v-for="action in primaryActions"
          :key="action.id"
          type="button"
          :disabled="!action.enabled"
          @click="runAction(action)"
        >
          {{ action.label }}
        </button>
        <button type="button" @click="refreshPage">Refresh</button>
      </div>

      <div class="view-switcher" role="tablist" aria-label="Resource view selector">
        <button
          v-for="view in viewOptions"
          :key="view.id"
          type="button"
          class="view-switch-pill"
          :class="{ active: activeView === view.id }"
          :aria-selected="activeView === view.id ? 'true' : 'false'"
          role="tab"
          @click="setView(view.id)"
        >
          {{ view.label }}
        </button>
      </div>

      <button
        v-if="isCompact"
        type="button"
        class="action-drawer-trigger"
        @click="actionDrawerOpen = true"
      >
        Actions
      </button>
    </div>

    <p class="action-active-view">Active view: {{ activeViewLabel }}</p>

    <div v-if="showMetrics" class="command-metrics text-body-secondary small">
      <span>{{ commandSurfaceMetrics.total }} {{ commandSurfaceMetrics.noun }}</span>
      <span>{{ commandSurfaceMetrics.selected }} selected</span>
    </div>

    <p v-if="feedback" class="action-feedback">{{ feedback }}</p>

    <div v-if="actionDrawerOpen" class="action-drawer-backdrop" @click="actionDrawerOpen = false">
      <aside class="action-drawer" role="dialog" aria-label="Action drawer" @click.stop>
        <div class="action-drawer-header">
          <h2>Actions</h2>
          <button type="button" @click="actionDrawerOpen = false">Close</button>
        </div>
        <div class="action-drawer-body">
          <section v-for="group in actionGroups" :key="group.key" class="action-drawer-group">
            <h3>{{ group.label }}</h3>
            <button
              v-for="action in group.actions"
              :key="action.id"
              type="button"
              :disabled="!action.enabled"
              @click="runAction(action)"
            >
              {{ action.label }}
            </button>
          </section>
        </div>
      </aside>
    </div>
  </div>
</template>
