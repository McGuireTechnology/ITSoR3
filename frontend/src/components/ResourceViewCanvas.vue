<script setup>
import { computed } from 'vue'
import { useRoute } from 'vue-router'
import { getSupportedViewsForRoute, normalizeViewId, getViewDefinition } from '../lib/resourceViews'

const route = useRoute()

const supportedViews = computed(() => getSupportedViewsForRoute(route))
const activeView = computed(() => normalizeViewId(route.query.view, supportedViews.value))
const activeDefinition = computed(() => getViewDefinition(activeView.value))
const renderRouteContent = computed(() => ['table', 'detail', 'form'].includes(activeView.value))

const sampleItems = [
  'Policy Compliance Review',
  'Quarterly Access Audit',
  'Tenant Access Request',
  'Identity Reconciliation',
  'OSCAL Catalog Import',
  'Control Mapping Validation',
]
</script>

<template>
  <div class="resource-view-canvas" :data-view="activeView">
    <div v-if="renderRouteContent" class="resource-view-content">
      <slot />
    </div>

    <section v-else class="resource-view-placeholder">
      <header class="resource-view-placeholder-header">
        <h2>{{ activeDefinition.label }} View</h2>
        <p>This view is active for the current route and can be backed by domain-specific data adapters.</p>
      </header>

      <div v-if="activeView === 'calendar'" class="calendar-grid">
        <div v-for="day in 30" :key="day" class="calendar-cell">
          <strong>{{ day }}</strong>
          <span v-if="day % 4 === 0">Audit event</span>
        </div>
      </div>

      <div v-else-if="activeView === 'deck'" class="deck-columns">
        <article class="deck-column">
          <h3>Backlog</h3>
          <p v-for="item in sampleItems.slice(0, 2)" :key="`backlog-${item}`">{{ item }}</p>
        </article>
        <article class="deck-column">
          <h3>In Progress</h3>
          <p v-for="item in sampleItems.slice(2, 4)" :key="`progress-${item}`">{{ item }}</p>
        </article>
        <article class="deck-column">
          <h3>Complete</h3>
          <p v-for="item in sampleItems.slice(4, 6)" :key="`done-${item}`">{{ item }}</p>
        </article>
      </div>

      <div v-else-if="activeView === 'gallery'" class="gallery-grid">
        <article v-for="item in sampleItems" :key="`gallery-${item}`" class="gallery-card">
          <h3>{{ item }}</h3>
          <p>Preview details and quick actions.</p>
        </article>
      </div>

      <div v-else-if="activeView === 'map'" class="map-placeholder">
        <div class="map-pin">•</div>
        <p>Map viewport with resource clusters and location filters.</p>
      </div>

      <div v-else-if="activeView === 'chart'" class="chart-placeholder">
        <div class="chart-bars">
          <span style="height: 30%" />
          <span style="height: 55%" />
          <span style="height: 72%" />
          <span style="height: 45%" />
          <span style="height: 82%" />
        </div>
        <p>Metric trend and comparison chart canvas.</p>
      </div>

      <div v-else-if="activeView === 'dashboard'" class="dashboard-grid">
        <article class="dashboard-tile" v-for="tile in ['Compliance', 'Coverage', 'Risk', 'Open Actions']" :key="tile">
          <h3>{{ tile }}</h3>
          <p>KPI widget</p>
        </article>
      </div>

      <div v-else-if="activeView === 'onboarding'" class="onboarding-flow">
        <ol>
          <li>Connect tenant context</li>
          <li>Choose resource template</li>
          <li>Validate policy mappings</li>
          <li>Complete initial submission</li>
        </ol>
      </div>

      <div v-else-if="activeView === 'card'" class="card-grid">
        <article class="summary-card" v-for="item in sampleItems" :key="`card-${item}`">
          <h3>{{ item }}</h3>
          <p>Status: Active</p>
        </article>
      </div>

      <div v-else class="generic-placeholder">
        <p>Selected view is available and awaiting domain renderer integration.</p>
      </div>
    </section>
  </div>
</template>
