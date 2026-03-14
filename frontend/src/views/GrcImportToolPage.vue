<script setup>
import { onMounted, ref } from 'vue'
import {
  createOscalImportRecord,
  listOscalImportRecords,
  reprocessOscalImportRecord,
} from '../lib/api'

const documentTypes = [
  { value: 'catalog', label: 'Catalog' },
  { value: 'profile', label: 'Profile' },
  { value: 'mapping', label: 'Mapping' },
  { value: 'assessment-plan', label: 'Assessment Plan' },
  { value: 'assessment-results', label: 'Assessment Results' },
  { value: 'poam', label: 'POA&M' },
  { value: 'component-definition', label: 'Component Definition' },
  { value: 'system-security-plan', label: 'System Security Plan' },
]

const selectedType = ref('catalog')
const title = ref('')
const importFile = ref(null)
const importFileName = ref('')
const fileInputKey = ref(0)
const loading = ref(true)
const creating = ref(false)
const error = ref('')
const status = ref('')
const records = ref([])
const reprocessingId = ref('')

function clearForm() {
  title.value = ''
  importFile.value = null
  importFileName.value = ''
  fileInputKey.value += 1
}

function handleFileChange(event) {
  const [file] = event?.target?.files || []
  importFile.value = file || null
  importFileName.value = file?.name || ''

  if (!title.value.trim() && file?.name) {
    title.value = String(file.name).replace(/\.[^.]+$/, '').trim()
  }
}

async function loadImportRecords() {
  loading.value = true
  error.value = ''

  try {
    records.value = await listOscalImportRecords()
  } catch (loadError) {
    error.value = loadError.message
  } finally {
    loading.value = false
  }
}

async function handleImport() {
  if (!importFile.value) {
    error.value = 'Select an OSCAL file to import.'
    return
  }

  creating.value = true
  error.value = ''
  status.value = ''

  try {
    const sourceContent = await importFile.value.text()
    const result = await createOscalImportRecord(selectedType.value, {
      sourceFilename: importFile.value.name,
      sourceContent,
      title: title.value.trim() || null,
    })

    const documentId = result?.import_record?.imported_document_id
    status.value = documentId
      ? `OSCAL file imported and persisted. Document ID: ${documentId}`
      : 'OSCAL file imported and persisted.'

    clearForm()
    await loadImportRecords()
  } catch (importError) {
    error.value = importError.message
  } finally {
    creating.value = false
  }
}

async function handleReprocess(recordId) {
  reprocessingId.value = recordId
  error.value = ''
  status.value = ''

  try {
    const result = await reprocessOscalImportRecord(recordId)
    const documentId = result?.import_record?.imported_document_id
    status.value = documentId
      ? `Import record reprocessed. Document ID: ${documentId}`
      : 'Import record reprocessed.'
    await loadImportRecords()
  } catch (reprocessError) {
    error.value = reprocessError.message
  } finally {
    reprocessingId.value = ''
  }
}

onMounted(loadImportRecords)
</script>

<template>
  <section class="panel card shadow-sm border-0 rounded-4 p-4 bg-brand-surface/70">
    <h2 class="h3 fw-bold mb-2 text-brand-deep">Tools · Import</h2>
    <p class="meta">Upload OSCAL files, persist source content for traceability, and reprocess imports when needed.</p>

    <p v-if="error" class="error section-gap">{{ error }}</p>
    <p v-else-if="status" class="meta section-gap">{{ status }}</p>

    <form class="form section-gap" @submit.prevent="handleImport">
      <label>
        OSCAL Document Family
        <select v-model="selectedType">
          <option v-for="item in documentTypes" :key="item.value" :value="item.value">{{ item.label }}</option>
        </select>
      </label>

      <label>
        Title (optional)
        <input v-model="title" type="text" />
      </label>

      <label>
        OSCAL File
        <input
          :key="fileInputKey"
          type="file"
          accept=".json,.oscal,.yaml,.yml,.xml,application/json,text/plain,application/xml,text/xml"
          required
          @change="handleFileChange"
        />
      </label>

      <p v-if="importFileName" class="meta">Selected file: {{ importFileName }}</p>

      <div class="d-flex gap-2 flex-wrap">
        <button class="btn btn-primary" type="submit" :disabled="creating">
          {{ creating ? 'Importing...' : 'Import File' }}
        </button>
        <button class="btn btn-outline-secondary" type="button" @click="clearForm">Clear</button>
      </div>
    </form>

    <div class="section-gap">
      <h3 class="h5 text-brand-deep">Import Records</h3>

      <p v-if="loading">Loading import records...</p>
      <ul v-else-if="records.length" class="user-list">
        <li v-for="record in records" :key="record.id">
          <div>
            <strong>{{ record.source_filename }}</strong>
            <div class="meta">
              {{ record.document_type }} · {{ record.source_format }} · status={{ record.status }}
            </div>
            <div class="meta">document={{ record.imported_document_id || 'none' }} · import={{ record.id }}</div>
          </div>
          <button
            class="btn btn-sm btn-outline-secondary"
            type="button"
            :disabled="reprocessingId === record.id"
            @click="handleReprocess(record.id)"
          >
            {{ reprocessingId === record.id ? 'Reprocessing...' : 'Reprocess' }}
          </button>
        </li>
      </ul>
      <p v-else class="meta">No import records yet.</p>
    </div>
  </section>
</template>
