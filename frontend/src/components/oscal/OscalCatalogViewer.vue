<script setup>
import { computed } from 'vue'

const props = defineProps({
  content: {
    type: Object,
    default: () => ({}),
  },
  search: {
    type: String,
    default: '',
  },
})

const catalog = computed(() => {
  if (!props.content || typeof props.content !== 'object' || Array.isArray(props.content)) {
    return null
  }

  const candidate = props.content.catalog
  if (!candidate || typeof candidate !== 'object' || Array.isArray(candidate)) {
    return null
  }

  return candidate
})

function toArray(value) {
  return Array.isArray(value) ? value : []
}

function countControls(controls) {
  return toArray(controls).reduce((count, control) => {
    return count + 1 + countControls(control?.controls)
  }, 0)
}

function countGroups(groups) {
  return toArray(groups).reduce((count, group) => {
    return count + 1 + countGroups(group?.groups)
  }, 0)
}

function appendControlRows(rows, controls, depth, contextPath) {
  for (const control of toArray(controls)) {
    const id = String(control?.id || '')
    const title = String(control?.title || '(untitled control)')
    const controlPath = contextPath ? `${contextPath} / ${id || title}` : id || title
    rows.push({
      kind: 'control',
      id,
      title,
      className: String(control?.class || ''),
      depth,
      path: controlPath,
      params: toArray(control?.params).length,
      parts: toArray(control?.parts).length,
      childControls: toArray(control?.controls).length,
    })

    appendControlRows(rows, control?.controls, depth + 1, controlPath)
  }
}

function appendGroupRows(rows, groups, depth, contextPath) {
  for (const group of toArray(groups)) {
    const id = String(group?.id || '')
    const title = String(group?.title || '(untitled group)')
    const groupPath = contextPath ? `${contextPath} / ${id || title}` : id || title
    rows.push({
      kind: 'group',
      id,
      title,
      className: String(group?.class || ''),
      depth,
      path: groupPath,
      params: toArray(group?.params).length,
      parts: toArray(group?.parts).length,
      groups: toArray(group?.groups).length,
      controls: toArray(group?.controls).length,
    })

    appendGroupRows(rows, group?.groups, depth + 1, groupPath)
    appendControlRows(rows, group?.controls, depth + 1, groupPath)
  }
}

const allRows = computed(() => {
  if (!catalog.value) {
    return []
  }

  const rows = []
  appendGroupRows(rows, catalog.value.groups, 0, '')
  appendControlRows(rows, catalog.value.controls, 0, '')
  return rows
})

const filteredRows = computed(() => {
  const term = String(props.search || '').trim().toLowerCase()
  if (!term) {
    return allRows.value
  }

  return allRows.value.filter((row) => {
    return [row.id, row.title, row.className, row.path].some((field) => String(field || '').toLowerCase().includes(term))
  })
})

const summary = computed(() => {
  if (!catalog.value) {
    return {
      groups: 0,
      controls: 0,
      params: 0,
      resources: 0,
    }
  }

  return {
    groups: countGroups(catalog.value.groups),
    controls: countControls(catalog.value.controls) + toArray(catalog.value.groups).reduce((total, group) => {
      return total + countControls(group?.controls)
    }, 0),
    params: toArray(catalog.value.params).length,
    resources: toArray(catalog.value?.back_matter?.resources).length,
  }
})

const metadata = computed(() => {
  const data = catalog.value?.metadata
  if (!data || typeof data !== 'object') {
    return {}
  }
  return data
})
</script>

<template>
  <section>
    <p v-if="!catalog" class="meta">This OSCAL document does not include a valid root <strong>catalog</strong> object.</p>

    <template v-else>
      <dl class="user-detail">
        <dt>Catalog UUID</dt>
        <dd>{{ catalog.uuid || '(missing)' }}</dd>
        <dt>Metadata Title</dt>
        <dd>{{ metadata.title || '(missing)' }}</dd>
        <dt>Version</dt>
        <dd>{{ metadata.version || '(missing)' }}</dd>
        <dt>OSCAL Version</dt>
        <dd>{{ metadata.oscal_version || metadata['oscal-version'] || '(missing)' }}</dd>
        <dt>Last Modified</dt>
        <dd>{{ metadata.last_modified || metadata['last-modified'] || '(missing)' }}</dd>
      </dl>

      <div class="meta section-gap">
        Groups: {{ summary.groups }} · Controls: {{ summary.controls }} · Parameters: {{ summary.params }} · Back-matter resources: {{ summary.resources }}
      </div>

      <p v-if="!filteredRows.length" class="meta section-gap">No catalog groups/controls match the current filter.</p>

      <div v-else class="table-responsive section-gap">
        <table class="table table-sm align-middle">
          <thead>
            <tr>
              <th scope="col">Node</th>
              <th scope="col">ID</th>
              <th scope="col">Class</th>
              <th scope="col">Details</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="row in filteredRows" :key="`${row.kind}-${row.path}`">
              <td>
                <div :style="{ paddingLeft: `${row.depth * 16}px` }">
                  <strong>{{ row.kind === 'group' ? 'Group' : 'Control' }}</strong>
                  <div>{{ row.title }}</div>
                </div>
              </td>
              <td>{{ row.id || '-' }}</td>
              <td>{{ row.className || '-' }}</td>
              <td v-if="row.kind === 'group'">
                groups={{ row.groups }} · controls={{ row.controls }} · params={{ row.params }} · parts={{ row.parts }}
              </td>
              <td v-else>
                child-controls={{ row.childControls }} · params={{ row.params }} · parts={{ row.parts }}
              </td>
            </tr>
          </tbody>
        </table>
      </div>
    </template>
  </section>
</template>
