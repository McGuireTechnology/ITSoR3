export const RESOURCE_VIEW_DEFINITIONS = [
  { id: 'calendar', label: 'Calendar' },
  { id: 'deck', label: 'Deck' },
  { id: 'table', label: 'Table' },
  { id: 'gallery', label: 'Gallery' },
  { id: 'detail', label: 'Detail' },
  { id: 'map', label: 'Map' },
  { id: 'chart', label: 'Chart' },
  { id: 'dashboard', label: 'Dashboard' },
  { id: 'form', label: 'Form' },
  { id: 'onboarding', label: 'Onboarding' },
  { id: 'card', label: 'Card' },
]

const LIST_DOMAINS = new Set([
  'users',
  'groups',
  'roles',
  'permissions',
  'tenants',
  'workspaces',
  'namespaces',
  'entity-types',
  'entity-records',
  'idm_people',
  'idm_identities',
  'idm_users',
  'idm_groups',
  'idm_group_memberships',
  'grc_control_catalogs_list',
  'grc_control_profiles_list',
  'grc_control_mappings_list',
  'grc_assessment_plans_list',
  'grc_assessment_results_list',
  'grc_assessment_poams_list',
  'grc_implementation_component_definitions_list',
  'grc_implementation_system_security_plans_list',
])

const OVERVIEW_DOMAINS = new Set([
  'auth_home',
  'idm_home',
  'customization_home',
  'grc_home',
])

const DETAIL_PATH_PATTERNS = [
  /^\/admin\/(users|groups|roles|permissions|tenants)\/[^/]+(?:\/.*)?$/,
  /^\/customization\/(workspaces|namespaces|entity-types|entity-records)\/[^/]+(?:\/.*)?$/,
]

const VIEW_SET_ALL = RESOURCE_VIEW_DEFINITIONS.map((view) => view.id)
const VIEW_SET_LIST = ['table', 'deck', 'gallery', 'card', 'calendar', 'map', 'chart', 'dashboard', 'detail', 'form']
const VIEW_SET_DETAIL = ['detail', 'form', 'card', 'table']
const VIEW_SET_OVERVIEW = ['dashboard', 'chart', 'table', 'card']

function isDetailPath(path) {
  return DETAIL_PATH_PATTERNS.some((pattern) => pattern.test(String(path || '')))
}

export function getSupportedViewsForRoute(route) {
  const domain = String(route?.meta?.domain || '')
  const path = String(route?.path || '')

  if (OVERVIEW_DOMAINS.has(domain)) {
    return VIEW_SET_OVERVIEW
  }

  if (isDetailPath(path)) {
    return VIEW_SET_DETAIL
  }

  if (LIST_DOMAINS.has(domain)) {
    return VIEW_SET_LIST
  }

  if (!domain) {
    return ['table']
  }

  return VIEW_SET_ALL
}

export function normalizeViewId(candidate, supportedViews) {
  const fallback = supportedViews?.[0] || 'table'
  if (!candidate) {
    return fallback
  }

  const normalized = String(candidate).toLowerCase()
  if (supportedViews.includes(normalized)) {
    return normalized
  }

  return fallback
}

export function getViewDefinition(viewId) {
  return RESOURCE_VIEW_DEFINITIONS.find((view) => view.id === viewId) || RESOURCE_VIEW_DEFINITIONS[2]
}
