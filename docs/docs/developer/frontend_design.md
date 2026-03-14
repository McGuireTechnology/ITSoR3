# Frontend Design

## Blade Architecture

The ITSoR frontend follows a four-blade workspace model that keeps global navigation, local navigation, primary content, and item-specific details visible at the same time.

- **Top Blade**: Global controls and workspace context.
- **Navigation Blade**: Multi-level information architecture and quick access.
- **Content Blade**: Primary list/table/grid work area.
- **Inspector Blade**: Contextual create/view/edit panel for a selected resource.

### Design Goals

- Preserve orientation by keeping navigation visible while users browse and edit resources.
- Reduce context switching by opening details in the Inspector instead of routing away from lists.
- Support progressive disclosure from broad scope (tenant/module) to narrow scope (single item).
- Maintain keyboard and screen reader accessibility across all blades.

### Responsive Behavior

- **Desktop (default)**: Four blades can be visible simultaneously.
- **Tablet**: Navigation and Inspector become collapsible drawers; Content remains primary.
- **Mobile**: One blade at a time, with explicit back/forward transitions and sticky top actions.

### State Model (High-Level)

- **Global UI state**: current tenant, authenticated user, theme, command palette/search open state.
- **Navigation state**: expanded hierarchy nodes, current section, favorites, recents.
- **Content state**: active filters, sort, pagination, selected row(s), loading/error/empty states.
- **Inspector state**: mode (`create`, `view`, `edit`), active item ID, dirty form fields, validation state.

### Routing Model

- Route path identifies selected section/view in the Navigation and Content blades.
- Optional query/param identifies selected resource for Inspector activation.
- Deep links should restore:
  - active tenant context,
  - selected section/view,
  - selected resource (if applicable),
  - key filter/search parameters.

## Top Blade

- App Drawer (Level 1)
- Branding
- Search
- Context Menus
  - Tenant Switcher
  - User Menu

### Responsibilities

- Hosts global navigation entry points and workspace-level actions.
- Displays application identity and active tenant/environment context.
- Provides universal search/command invocation.
- Exposes user account actions, preferences, and session controls.

### Interaction Details

- App Drawer opens primary modules and cross-cutting tools.
- Search supports keyboard-first flow (open, type, arrow navigate, enter to route).
- Tenant Switcher updates global context and triggers data refresh for current view.
- User Menu includes profile, settings, help/documentation, and sign out.

### Accessibility Expectations

- Every menu and drawer must be keyboard operable.
- Search must expose ARIA combobox/listbox semantics.
- Focus must return to the trigger after menus/dialogs close.

## Navigation Blade

- Hierarchy
  - Dashboard
  - Sections (Level 2)
    - Resources (Level 3)
      - Views (Level 4)
- Favorites
- Recents

### Responsibilities

- Presents hierarchical app structure and current location.
- Supports quick re-entry into frequently used or recent locations.
- Persists user-specific expansion/collapse preferences.

### Hierarchy Behavior

- Selecting a node updates route and Content Blade dataset.
- Expanding/collapsing nodes should not lose current selection.
- Highlighting should distinguish:
  - active node,
  - ancestor chain,
  - nodes with pending alerts or counts (if available).

### Favorites and Recents

- **Favorites** are user-pinned routes/resources and persist across sessions.
- **Recents** are time-ordered and auto-pruned with a maximum item cap.
- Both sections should allow one-click navigation and keyboard selection.

### Implementation Notes

- Use route metadata to drive labels, icons, and visibility rules.
- Keep menu configuration centralized to avoid duplicated navigation logic.
- Guard navigation entries based on authorization claims.

## Content Blade

Typically used for displaying lists of resources.

### Responsibilities

- Displays the primary working set for the selected navigation context.
- Supports discovery, filtering, sorting, and bulk operations.
- Coordinates selection state with the Inspector Blade.

### Supported Resource Views

The frontend must support the following resource view types as first-class views under each resource where applicable:

- Calendar
- Deck
- Table
- Gallery
- Detail
- Map
- Chart
- Dashboard
- Form
- Onboarding
- Card

### Resource View Contracts

- Each view type is route-addressable and deep-linkable.
- Each view supports loading, empty, and error states.
- Each view uses consistent top-level actions (refresh, filter/search when relevant, create when permitted).
- Each view integrates with authorization constraints for visibility and actions.

### Resource View Expectations

- **Calendar**: time-based rendering (day/week/month), range navigation, and item click-through to Inspector.
- **Deck**: stacked/swimlane-style organization with drag/drop (when permitted) and quick status transitions.
- **Table**: dense tabular display with sorting, filtering, pagination, column visibility, and bulk selection.
- **Gallery**: visual tile/grid layout with preview-first browsing and keyboard navigable selection.
- **Detail**: single-record canonical presentation for rich read-only review outside edit mode.
- **Map**: geospatial plotting with clustering at scale, viewport filtering, and coordinate-safe fallbacks.
- **Chart**: analytical trend/comparison views with selectable metrics, ranges, and drill-down affordances.
- **Dashboard**: composed KPI widgets with consistent refresh cadence and cross-widget navigation links.
- **Form**: create/update workflows with schema-driven validation and staged save/submit behaviors.
- **Onboarding**: guided first-run/first-resource experience with progress markers and resume capability.
- **Card**: compact summary card layout optimized for scanning, pinning, and lightweight actions.

### View Capability Matrix

Each resource view should declare capability support explicitly to prevent inconsistent UX.

- `supportsFilter`
- `supportsSort`
- `supportsSearch`
- `supportsPagination`
- `supportsBulkSelection`
- `supportsInlineEdit`
- `supportsExportCsv`
- `supportsImportCsv`
- `supportsItemSelection`
- `supportsInspectorBinding`

If a capability is unsupported for a view, the related action/control must be hidden (not shown disabled).

### View Registration Model

- Views are registered per resource type via metadata/config rather than hard-coded branching.
- Registration metadata should define:
  - supported view IDs,
  - default view,
  - required capabilities/data dependencies,
  - feature flags or tenant constraints.
- If a preferred view is unavailable, fallback order should resolve to `table` then `detail`.

### View Patterns

- Data table for structured, high-density resources.
- Card grid for visual or summary-oriented resources.
- Empty state with contextual call-to-action for first-time workflows.
- Error state with retry and diagnostic context.

### Data Interaction Model

- Use server-backed pagination/sorting/filtering for large collections.
- Debounce search/filter input where appropriate.
- Display skeleton/loading placeholders to preserve layout stability.
- Keep row selection stable across refresh when IDs remain present.

### Actions

- Primary actions: create, import, bulk update, export (where permitted).
- Secondary actions: row-level context menu (view/edit/archive/delete).
- Selecting a row opens or updates Inspector context without route loss.

## View Actions Framework

All resource views (Calendar, Deck, Table, Gallery, Detail, Map, Chart, Dashboard, Form, Onboarding, Card) must expose actions through either an Action Bar or an Action Drawer.

### Action Bar vs Action Drawer

- **Desktop**: use a persistent **Action Bar** at the top of the active view.
- **Tablet/Mobile**: use an **Action Drawer** (bottom sheet or side drawer) for secondary actions; keep 1-2 highest-priority actions visible.
- If horizontal space is constrained, overflow extra actions into a `More` menu/drawer section.
- Actions must be policy-aware (hidden or disabled with clear reason).

### Action Placement Rules

- **View-level actions** apply to the current view/dataset and appear in the Action Bar/Drawer.
- **Row/item-level actions** appear in row menus, item cards, map pins, chart points, or Inspector header.
- **Bulk actions** appear only when multi-select is active.
- Destructive actions must require confirmation.

### Action Types

The system supports four action categories:

- Navigation action types
- Data-change action types
- External communication action types
- Grouped action type

### Navigation Action Types

- **Copy row and edit copy**: duplicate current row and open edit form for the new row.
- **Edit this row**: edit current row.
  - Mobile/tablet/legacy desktop: open separate form.
  - Desktop behavior options:
    - **Edit in place**: editable fields in current detail context.
    - **Edit in form**: open dedicated form (default).
- **Export this view to CSV**: export current view rows; desktop browser only.
  - Support locale-aware CSV formatting.
  - Allow export of full or filtered rows based on current filter state.
- **Go to another app**: navigate by app deep link target.
- **Go to another view in this app**: navigate by view deep link target.
- **Import CSV for this view**: upload and import rows into current dataset context.
- **Open form to add new row**: launch create flow for current table/resource.

### Data-Change Action Types

- **Delete this row**: remove current row with confirmation and authorization check.
- **Execute action on a set of rows**: expression/rule-based bulk execution.
  - Requires referenced table, row set expression, and referenced action.
  - Must run with step-level validation and per-row success/failure reporting.
- **Set values of columns in this row**: update one or more mutable columns.
  - Common use: status changes, assignment, counters, timestamps, location updates.
  - Must block updates to immutable/system-managed columns.
- **Add new row to another table using this row**: cross-table create using mapped values.
  - If provided row identifier already exists in target, behavior may resolve to update (platform policy dependent).

### External Communication Action Types

- **Go to website**: open target URL.
  - Support in-app open or external browser launch.
- **Open file**: launch file viewer for referenced file asset.
- **Start email**: open mail client with computed `to`, `subject`, and `body`.
- **Start phone call**: open dialer with computed destination.
- **Start text message**: open messaging client with computed recipient and message.

### Grouped Action Type

- **Execute sequence of actions**: run multiple actions in defined order.
- Execution rules:
  - Actions run one-by-one.
  - Validation is enforced at each step.
  - At most one navigation or external action should execute; once executed, grouped flow ends.

### Action Definition Model

Each action definition should include:

- `id`, `label`, `icon`, `category`
- `scope` (`view`, `item`, `bulk`)
- `visibilityRule`, `enabledRule`, `confirmationRule`
- `handlerType` (`navigation`, `dataChange`, `external`, `grouped`)
- `target` or `payloadTemplate` (expression-capable)
- `telemetryEventName`

### Action Execution Lifecycle

All actions follow a common lifecycle:

1. Resolve context (tenant, user, route, current row/selection).
2. Evaluate visibility/enabled/confirmation rules.
3. Validate required inputs and policy constraints.
4. Execute handler.
5. Reconcile UI state (refresh data, update selection, close/open inspector).
6. Emit telemetry and audit event with result.

All execution outcomes must be normalized as:

- `success`
- `partial_success`
- `validation_error`
- `authorization_error`
- `execution_error`

### Action UX and Safety Requirements

- Show disabled reason text/tooltips when actions are unavailable.
- Provide undo where feasible for non-destructive reversible actions.
- Display progress and completion feedback for long-running actions.
- Surface partial failures with actionable retry information.
- Log action invocation and outcome for audit/telemetry.

### Action Limits and Platform Constraints

- CSV export is desktop-only.
- Import and external communication actions should validate platform support before rendering.
- Grouped actions may contain multiple steps, but only one terminal navigation/external step should run.
- Actions that mutate data must be idempotency-aware when retried after transient failures.

## Inspector Blade

Typically used for Creating, Viewing, and Editing Individual Resource Items.

### Responsibilities

- Shows detailed metadata and editable fields for selected resources.
- Handles record lifecycle tasks (create, edit, validate, save, delete/archive).
- Supports context-preserving review without leaving the Content Blade.

### Modes

- **Create**: initialized form with defaults and required field indicators.
- **View**: read-only display with related actions and audit metadata.
- **Edit**: mutable form with validation and unsaved-change detection.

### View-to-Inspector Behavior

- Calendar/Deck/Table/Gallery/Card row-or-item selection opens Inspector in `view` mode.
- Detail view can render entirely in Content Blade or bind to Inspector for split-view workflows.
- Dashboard/Chart/Map interactions can open filtered lists or specific resources in Inspector.
- Form and Onboarding flows may run in Content Blade full-width, with Inspector reserved for linked resource context.

### Form and Validation Behavior

- Validate required fields inline and summarize errors at save attempt.
- Disable destructive actions when policy or state forbids them.
- Prevent accidental loss with unsaved-changes confirmation on close/route change.
- On successful save, refresh Content Blade data and maintain selection focus.

### Secondary Panels (Optional)

- Related resources
- Activity/audit trail
- Attachments or evidence
- Policy/compliance references

## Cross-Blade Interaction Contracts

- Navigation selection drives Content dataset scope.
- Content selection drives Inspector target resource.
- Top Blade tenant/context changes invalidate and reload Navigation + Content + Inspector.
- Inspector save/delete operations emit events so Content can refresh efficiently.

## API and Query Contracts

### View Query Parameters

Views should use a consistent query contract so deep links and browser navigation remain stable.

- `view`: active view ID (`table`, `calendar`, `map`, etc.)
- `q`: free-text search
- `filter`: serialized filter expression/model
- `sort`: sort field and direction
- `page`: page index/cursor
- `selected`: selected resource ID for Inspector binding
- `range`: time range token for calendar/chart views

Unknown query params should be ignored but preserved when possible to avoid breaking linked integrations.

### Resource Data Shape (Minimum)

Each resource payload should include:

- stable `id`
- display `title`
- `status` (if lifecycle-driven)
- `updatedAt` and `updatedBy`
- optional `location` for map-enabled resources
- optional `startAt`/`endAt` for time-based views

### Concurrency and Conflict Handling

- Include version token/etag in update paths.
- On conflict, present a non-destructive conflict UI (reload, compare, retry edit).
- Never silently overwrite a newer server version.

## Accessibility and Internationalization

### Accessibility Baseline

- Meet WCAG 2.2 AA for keyboard, contrast, focus order, and semantic labeling.
- Every action in bar/drawer must have an accessible name.
- Data-dense views (table/deck/gallery) must support keyboard-only item traversal.
- Announce async action outcomes via ARIA live regions.

### Internationalization and Localization

- Externalize all user-facing strings.
- Format dates, times, numbers, and CSV output by active locale.
- Support right-to-left layout behavior for blades and navigation hierarchy.

## Operational Readiness

### Feature Flags and Rollout

- Gate major views and high-risk actions behind feature flags.
- Support tenant-scoped and role-scoped rollout.
- Include safe fallback view when a flagged feature is disabled.

### Audit and Compliance Signals

- Capture who invoked data-changing actions, when, and on which resource IDs.
- Store pre/post summaries for critical state transitions when policy requires it.
- Correlate frontend action events with backend trace/request IDs.

## Performance and Reliability

- Lazy-load section views and large feature modules.
- Cache recently visited resource lists with bounded TTL.
- Use optimistic updates only for low-risk reversible operations.
- Standardize API error handling with user-friendly messages and trace IDs.

## Security and Authorization

- Hide or disable controls based on effective permissions.
- Enforce server-side authorization regardless of UI visibility.
- Avoid exposing sensitive IDs/secrets in client logs or URLs.

## Telemetry and Observability

- Track navigation transitions, search usage, and inspector save outcomes.
- Emit structured events for performance timing (load, render, interaction latency).
- Record recoverable vs. blocking errors to guide UX and API improvements.

## Testing Strategy

- Unit tests for blade-level state stores/composables.
- Component tests for tables, filters, forms, and validation rules.
- End-to-end tests for core flows:
  - navigate hierarchy,
  - open resource,
  - edit and save,
  - tenant switch,
  - authorization-constrained actions.

## Definition of Done (Frontend PR Checklist)

Use this checklist for any PR that introduces or changes frontend behavior.

### Architecture and UX

- [ ] Change aligns with four-blade architecture (Top, Navigation, Content, Inspector).
- [ ] Resource view behavior is consistent with registered view contracts.
- [ ] Action Bar/Action Drawer behavior is correct for desktop/tablet/mobile.
- [ ] Empty, loading, and error states are implemented for affected views.
- [ ] Deep-link routing restores expected context (view, filters, selected item).

### Actions and Safety

- [ ] Actions are defined via metadata model (`scope`, rules, handler type, target/payload).
- [ ] Visibility and enablement rules are enforced before execution.
- [ ] Destructive actions require confirmation.
- [ ] Grouped actions follow sequencing rules and stop after terminal nav/external step.
- [ ] User feedback is shown for success, partial success, and failure outcomes.

### Data and API Contracts

- [ ] Query parameters follow shared contract (`view`, `q`, `filter`, `sort`, `page`, `selected`, `range`).
- [ ] Data payloads include required minimum fields (ID/title/audit metadata and view-specific fields).
- [ ] Mutation flows include concurrency handling (version token/etag where applicable).
- [ ] Conflict resolution path is implemented (reload/compare/retry; no silent overwrite).

### Accessibility and Localization

- [ ] Keyboard-only interaction works for all added controls and item traversal.
- [ ] Focus management is correct for menus, drawers, dialogs, and inspector transitions.
- [ ] Accessible names/labels are present for all actions.
- [ ] Strings are localized and date/number formats honor active locale.
- [ ] RTL layout impact is validated where applicable.

### Security and Authorization

- [ ] Unauthorized actions/views are hidden or disabled per policy.
- [ ] Frontend behavior does not imply authorization without server enforcement.
- [ ] Sensitive data is not leaked in URLs, logs, or client error payloads.

### Performance and Reliability

- [ ] Large views/modules are lazy-loaded where appropriate.
- [ ] Expensive queries/interactions are debounced or paginated.
- [ ] Long-running actions show progress and avoid duplicate submissions.
- [ ] Retry handling is safe and idempotency-aware for data-changing actions.

### Observability and Compliance

- [ ] Telemetry events are emitted for key interactions and action outcomes.
- [ ] Errors include correlation/trace identifiers where available.
- [ ] Audit fields/events are captured for data-changing actions.

### Testing and Quality Gates

- [ ] Unit/component tests cover changed logic and UI states.
- [ ] E2E tests cover the primary happy path and at least one error/authorization path.
- [ ] Existing tests pass and no unrelated snapshots/contracts are broken.
- [ ] Documentation is updated (view/action behavior, config, known limitations).

### Release Readiness

- [ ] Feature flags are in place for high-risk or tenant-specific changes.
- [ ] Rollback/fallback behavior is documented (including default view fallback).
- [ ] Migration notes are included if route/query/action metadata changed.