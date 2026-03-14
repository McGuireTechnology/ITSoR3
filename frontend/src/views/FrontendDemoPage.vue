<script setup>
import { computed } from 'vue'
import { useRoute } from 'vue-router'

const route = useRoute()

const capabilityRows = [
  { view: 'Calendar', filter: '✓', sort: '✓', search: '✓', pagination: '—', bulk: '—', inspector: '✓' },
  { view: 'Deck', filter: '✓', sort: '✓', search: '✓', pagination: '—', bulk: '✓', inspector: '✓' },
  { view: 'Table', filter: '✓', sort: '✓', search: '✓', pagination: '✓', bulk: '✓', inspector: '✓' },
  { view: 'Gallery', filter: '✓', sort: '✓', search: '✓', pagination: '✓', bulk: '✓', inspector: '✓' },
  { view: 'Detail', filter: '—', sort: '—', search: '—', pagination: '—', bulk: '—', inspector: '✓' },
  { view: 'Map', filter: '✓', sort: '—', search: '✓', pagination: '—', bulk: '—', inspector: '✓' },
  { view: 'Chart', filter: '✓', sort: '—', search: '✓', pagination: '—', bulk: '—', inspector: '✓' },
  { view: 'Dashboard', filter: '✓', sort: '—', search: '✓', pagination: '—', bulk: '—', inspector: '✓' },
  { view: 'Form', filter: '—', sort: '—', search: '—', pagination: '—', bulk: '—', inspector: '✓' },
  { view: 'Onboarding', filter: '—', sort: '—', search: '—', pagination: '—', bulk: '—', inspector: '✓' },
  { view: 'Card', filter: '✓', sort: '✓', search: '✓', pagination: '✓', bulk: '✓', inspector: '✓' },
]

const actionGroups = {
  Navigation: ['Copy row + edit copy', 'Edit row', 'Open add form', 'Go to another app/view', 'Export/Import CSV'],
  'Data Change': ['Delete row', 'Execute on row set', 'Set column values', 'Add row to another table'],
  External: ['Go to website', 'Open file', 'Start email', 'Start phone call', 'Start text message'],
  Grouped: ['Execute sequence of actions with step validation'],
}

const activeView = computed(() => String(route.query.view || 'table'))
</script>

<template>
  <section class="frontend-demo-page panel card shadow-sm border-0 rounded-4 p-4 bg-brand-surface/70">
    <h2 class="h3 fw-bold mb-2 text-brand-deep">Frontend Design Demo</h2>
    <p class="meta">
      Integrated demo route for the ITSoR frontend design system. Use the action bar and view selector above to switch views.
    </p>

    <div class="demo-badges section-gap">
      <span class="badge">Blade Architecture</span>
      <span class="badge">Action Bar / Drawer</span>
      <span class="badge">11 Resource Views</span>
      <span class="badge">Inspector Modes</span>
      <span class="badge">Route + Query Driven</span>
    </div>

    <section class="section-gap">
      <h3 class="h5 text-brand-deep">Active View</h3>
      <p class="meta">Current query view: <strong>{{ activeView }}</strong></p>
      <p class="meta">
        For `calendar`, `deck`, `gallery`, `map`, `chart`, `dashboard`, `onboarding`, and `card`, the shared Resource View Canvas renders demo placeholders.
      </p>
    </section>

    <section class="section-gap">
      <h3 class="h5 text-brand-deep">Capability Matrix</h3>
      <div class="table-responsive">
        <table class="table table-sm align-middle">
          <thead>
            <tr>
              <th>View</th>
              <th>Filter</th>
              <th>Sort</th>
              <th>Search</th>
              <th>Pagination</th>
              <th>Bulk</th>
              <th>Inspector</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="row in capabilityRows" :key="row.view">
              <td><strong>{{ row.view }}</strong></td>
              <td>{{ row.filter }}</td>
              <td>{{ row.sort }}</td>
              <td>{{ row.search }}</td>
              <td>{{ row.pagination }}</td>
              <td>{{ row.bulk }}</td>
              <td>{{ row.inspector }}</td>
            </tr>
          </tbody>
        </table>
      </div>
    </section>

    <section class="section-gap">
      <h3 class="h5 text-brand-deep">Action Taxonomy Coverage</h3>
      <div class="demo-action-groups">
        <article v-for="(actions, group) in actionGroups" :key="group" class="demo-action-group">
          <h4>{{ group }}</h4>
          <ul>
            <li v-for="action in actions" :key="action">{{ action }}</li>
          </ul>
        </article>
      </div>
    </section>
  </section>
</template>

<style scoped>
.frontend-demo-page .badge {
  display: inline-flex;
  align-items: center;
  padding: 0.25rem 0.55rem;
  margin-right: 0.35rem;
  margin-bottom: 0.35rem;
  border: 1px solid color-mix(in srgb, var(--itsor-purple) 35%, #cbd5e1);
  border-radius: 999px;
  background: #ffffff;
  color: #4c1d95;
  font-size: 0.75rem;
}

.demo-action-groups {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(220px, 1fr));
  gap: 0.75rem;
}

.demo-action-group {
  border: 1px solid #dbe5f1;
  border-radius: 0.65rem;
  background: #ffffff;
  padding: 0.65rem;
}

.demo-action-group h4 {
  margin: 0 0 0.45rem;
  color: var(--itsor-deep-blue);
  font-size: 0.95rem;
}

.demo-action-group ul {
  margin: 0;
  padding-left: 1rem;
}
</style>
