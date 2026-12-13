# FamilyHub API Endpoints

> Local interactive docs: http://localhost:5173/docs through the keyed Vite proxy.

The backend requires `X-FamilyHub-API-Key` on every HTTP path except
`/api/health`. The Cloudflare Worker and local Vite proxy add this header;
never expose the key to the browser. Account-specific endpoints also require
the user's session cookie.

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

### Planner
- `GET /api/planner` - Get current planner state
- `PUT /api/planner` - Update planner state (with revision control)

### Planner Items (Advanced) ✅ NEW
Planner item endpoints accept `app_id` as a query parameter. It must identify
an Activity Planner in the active Family Space; it may be omitted only when
that space has exactly one Activity Planner. Existing item IDs cannot be used
through another planner instance.

- `POST /api/planner/items` - Create item
- `GET /api/planner/items` - List items (filter: status=pending/completed)
- `GET /api/planner/items/{id}` - Get item + completion history
- `PUT /api/planner/items/{id}` - Update item metadata
- `POST /api/planner/items/{id}/complete` - Mark complete
- `POST /api/planner/items/{id}/reset` - Reset to pending
- `DELETE /api/planner/items/{id}` - Delete item

### App Store and Family Apps
- `GET /api/app-catalog` - List available app templates (requires a family session)
- `GET /api/family/apps` - List app instances in the active Family Space
- `POST /api/family/apps` - Add an instance (owner only), with `{"template":"activity-planner","name":"Meals"}` or template `sound-space`

New Family Spaces start empty. A migration adds one instance of each app to
existing spaces and assigns their existing planner items and completion history
to the default Activity Planner. Existing device-local Sound Space settings
remain available to the migrated Sound Space on that device. See the deployment
backup guidance before applying migrations.

### Appliances
- `GET /api/appliances` - Get appliance catalog
- `GET /api/family/appliances` - Get family's enabled appliances
- `POST /api/appliances/toggle` - Enable/disable appliance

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
- `POST /api/account` - Create family, manage account actions

### Planner

- `GET /api/planner` - Get family planner state
- `PUT /api/planner` - Update family planner state (with revision control)

### Appliances

- `GET /api/appliances` - List all available appliances
- `GET /api/family/appliances` - Get family's enabled appliances
- `POST /api/family/appliances/{id}/toggle` - Toggle appliance status

Local auto-generated API documentation is available at http://localhost:5173/docs.

## 📈 API Summary

**Total Endpoints**: 20 implemented and tested  
**Total Tests**: 75 passing ✅  
**Code Added**: ~2,200 lines (models, endpoints, tests)

| Component | Phase | Endpoints | Tests | Status |
|-----------|-------|-----------|-------|--------|
| Authentication | 2 | 3 | 10 | ✅ Complete |
| Account Management | 2 | 4 | 9 | ✅ Complete |
| Planner (Basic) | 2 | 2 | 8 | ✅ Complete |
| Appliances | 2 | 4 | 4 | ✅ Complete |
| **Planner Items (Advanced)** | **3.1** | **7** | **25** | **✅ Complete** |
| Statistics | 3.2 | — | — | 🔮 Planned |
