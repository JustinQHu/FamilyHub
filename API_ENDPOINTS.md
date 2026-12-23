# FamilyHub API Endpoints

> Local interactive docs: http://localhost:5173/docs through the keyed Vite proxy.

The backend requires `X-FamilyHub-API-Key` on every HTTP path except
`/api/health`. The Cloudflare Worker and local Vite proxy add this header;
never expose the key to the browser. Account-specific endpoints also require
the user's session cookie. Platform-admin endpoints additionally require the
session user's email to be on the `ADMIN_EMAILS` allowlist (see
[Platform Admin Metrics](#platform-admin-metrics)).

## 📡 API Endpoints

### Authentication & Account
- `POST /api/auth/register/start` - Register step 1: email a 6-digit code (409 if the account already exists)
- `POST /api/auth/register/verify` - Register step 2: check the code
- `POST /api/auth/register` - Register step 3: code + name + password → creates the account and session
- `POST /api/auth/login` - Existing users: email + password → session cookie
- `GET /api/account` - Get user account & active family
- `POST /api/account/create-family` - Create new family
- `POST /api/account/invite-member` - Invite user to family
- `POST /api/account/join-family` - Accept family invitation
- `POST /api/account/switch-family` - Select active family for this session

### Settings, audit, and notifications
- `GET /api/settings/user` - Current account preferences; unset language/theme are `null`
- `PUT /api/settings/user` - Update any of `locale` (`en`/`zh`), `theme` (`light`/`dark`), `familyNotifications`, `plannerNotifications`
- `GET /api/family/settings` - Active family name and IANA timezone (defaults to UTC)
- `PUT /api/family/settings` - Update name and timezone (owner only)
- `GET /api/family/audit?limit=50&offset=0` - Active-family audit events (owner only)
- `GET /api/family/notifications?limit=50&offset=0` - Current user's visible active-family notifications
- `GET /api/family/notifications/unread-count` - Count unread visible notifications
- `POST /api/family/notifications/{id}/read` - Mark a visible notification read

Audit and notification pages accept limits from 1 to 100. Events are created
with their corresponding mutation, not backfilled. Notifications are delivered
to other eligible family members according to their preferences at event time;
MiniApp-linked notifications are hidden if access is revoked. Records omit activity
descriptions and invitation email addresses.

### Legacy family-wide planner
- These endpoints are owner-only in account mode and do not provide per-MiniApp isolation.
- `GET /api/planner` - Get current planner state
- `PUT /api/planner` - Update planner state (with revision control)

### Planner Items (Advanced) ✅ NEW
Planner item endpoints accept `app_id` as a query parameter. It must identify
an accessible Activity Planner in the active Family Space; it may be omitted
only when exactly one planner is accessible to the caller. Existing item IDs
cannot be used through another planner instance. Only owners can edit or delete
items; members with MiniApp access can create, complete and reset them.

- `POST /api/planner/items` - Create item
- `GET /api/planner/items` - List items (filter: status=pending/completed)
- `GET /api/planner/items/{id}` - Get item + completion history
- `PUT /api/planner/items/{id}` - Update item metadata
- `POST /api/planner/items/{id}/complete` - Mark complete
- `POST /api/planner/items/{id}/reset` - Reset to pending
- `DELETE /api/planner/items/{id}` - Delete item
- `GET /api/planner/stats/summary` - Current items, popular items, and member completion counts
- `GET /api/planner/history?limit=50&offset=0` - Paginated completion history

Statistics and history use the same `app_id` selection and authorization as
planner items. Deleting an item removes its completion history and counts.
History accepts limits from 1 to 100; timestamps are UTC.

### Explore MiniApps and Family MiniApps
The user-facing term is MiniApp; existing endpoint paths and identifiers remain unchanged.

- `GET /api/app-catalog` - List available MiniApp templates (requires a family session)
- `GET /api/family/apps` - List accessible MiniApp instances in the active Family Space
- `GET /api/family/members` - List members available for MiniApp access selection (owner only); IDs are membership IDs
- `POST /api/family/apps` - Add an instance (owner only), for example `{"template":"activity-planner","name":"Meals","accessMode":"selected","memberIds":["membership-id"]}`. Omitted access defaults to `all`.
- `PUT /api/family/apps/{id}/access` - Change access (owner only), with `{"accessMode":"all","memberIds":[]}` or `{"accessMode":"selected","memberIds":["membership-id"]}`

Owners always have access. `all` includes future members; `selected` grants
access only to the listed current members. Existing MiniApps migrate to `all`.
The server checks access on each planner request. Sound Space settings and
playback are device-local and cannot be remotely erased.

New Family Spaces start empty. A migration adds one instance of each MiniApp to
existing spaces and assigns their existing planner items and completion history
to the default Activity Planner. Existing device-local Sound Space settings
remain available to the migrated Sound Space on that device. See the deployment
backup guidance before applying migrations.

### Appliances
- `GET /api/appliances` - Get appliance catalog
- `GET /api/family/appliances` - Get family's enabled appliances
- `POST /api/family/appliances/{id}/toggle` - Enable/disable appliance (owner only)

### Platform Admin Metrics

All endpoints are read-only and aggregate across **all** families. They
require the session cookie **and** a platform-admin session: the user's email
must be listed in the backend `ADMIN_EMAILS` setting (comma-separated,
case-insensitive). Family ownership does not grant access. Unauthenticated
requests return `401`; authenticated non-admins return `403`. When
`ADMIN_EMAILS` is empty (the default), access is fail-closed and every
request returns `403`. The `/admin` page in the SPA calls the first five
endpoints; `/health` is API-only.

- `GET /api/admin/metrics/overview?days=30` - Platform totals plus activity in the last `days` days (1–365): user/family counts, memberships, planner items/completions, sessions, pending email codes, family apps, enabled appliances. "Active" users/families are distinct audit-log actors/families in the window.
- `GET /api/admin/metrics/users?limit=50&offset=0` - Paginated users, newest first, with family counts and last activity.
- `GET /api/admin/metrics/families?limit=50&offset=0` - Paginated families, newest first, with member/planner-item/completion counts and last activity.
- `GET /api/admin/metrics/planner?days=30` - Planner totals, completions in the window (1–365 days), completions by day, top 10 items, and completions by member.
- `GET /api/admin/metrics/activity?limit=50&offset=0&action=` - Paginated global audit log, newest first, optionally filtered by `action` (max 40 chars).
- `GET /api/admin/metrics/health` - Database connectivity check plus row counts for the main tables (distinct from the public `GET /api/health`).

List endpoints accept `limit` from 1 to 100 and `offset` from 0. Response
fields use camelCase; timestamps are ISO-8601 UTC with a `Z` suffix.

**Interactive API Docs**: http://localhost:5173/docs through the local Vite proxy

## 🔌 API Endpoints

### Health Check

- `GET /api/health` - System health status

### Authentication

- `POST /api/auth/register/start`, `/register/verify`, `/register` - Email code → name + password → account
- `POST /api/auth/login` - Email + password → session
- `POST /api/auth/logout` - Clear session

### Account & Family Management

- `GET /api/account` - Get current user and families
- `POST /api/account/create-family`, `/switch-family`, `/invite-member`, `/join-family` - Manage families

### Planner

- `GET /api/planner` - Get legacy family planner state (owner only)
- `PUT /api/planner` - Update legacy family planner state (owner only, with revision control)

### Appliances

- `GET /api/appliances` - List all available appliances
- `GET /api/family/appliances` - Get family's enabled appliances
- `POST /api/family/appliances/{id}/toggle` - Toggle appliance status

### Platform Admin Metrics

- `GET /api/admin/metrics/overview?days=30` - Platform totals and windowed activity (platform admin only)
- `GET /api/admin/metrics/users`, `/families`, `/activity` - Paginated users, families, and global audit log (platform admin only)
- `GET /api/admin/metrics/planner?days=30` - Planner totals, completions by day, top items, completions by member (platform admin only)
- `GET /api/admin/metrics/health` - Database check plus table row counts (platform admin only)

Local auto-generated API documentation is available at http://localhost:5173/docs.
