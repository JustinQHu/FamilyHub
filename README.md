# FamilyHub

FamilyHub is a responsive Vue app with two features: **Activity Planner**, a shared activity picker, and **Sound Space**, a device-local background-noise player for focus, relaxation, and sleep.

It supports two **deployment modes** that control authentication and data persistence:

- **Simple mode** (`DEPLOYMENT_MODE=simple`): Shared passcode protection and planner data persisted in a GitHub Discussion. This is the default.
- **Full mode** (`DEPLOYMENT_MODE=full`): Multi-tenant email authentication, family management, invitations, and planner data persisted in Cloudflare D1. Families and their data are isolated. Each user can create or join families and manage multiple planners.

**Everything is controlled by `DEPLOYMENT_MODE`. Both modes always require authentication (passcode in simple mode, email in full mode) and always persist data (GitHub Discussion or D1).**

## Using FamilyHub

### Simple Mode (Default)

Open the app and log in with the shared passcode. Use the navigation menu to switch between Activity Planner and Sound Space; the menu moves to the top on smaller screens.

### Full Mode

Visit the home page to sign in with email or register. After confirming your email link, create a family or join an invited one. Each family has its own planner; you can switch between families you are a member of. Sound Space settings remain local to your browser.

| Page | URL | Purpose |
| --- | --- | --- |
| Home / Login | `/` | Registration, sign-in, and family selection (full mode only). In simple mode, redirects to Activity Planner after passcode login. |
| Activity Planner | `/planner/` | Manage, choose, and track family activities. Protected by passcode (simple mode) or email login (full mode). |
| Sound Space | `/sleep/` | Play background noise for focus, relaxation, or sleep. Protected by passcode (simple mode) or email login (full mode). |

Direct visits and refreshes work at each URL. The HTML entry points all load the same Vue app; switching pages within the app does not reload it.

### Activity Planner

![Earlier planner interface showing activities, the weighted chooser, and completed activities](docs/family-planner.png)

The screenshot predates the Activity Planner rename.

- Add family activities and prevent duplicate pending entries.
- Edit pending activities while preserving their completion history.
- Remove activities that are no longer desired.
- Spin an animated, weighted chooser that favors activities completed fewer times.
- Mark the selected activity completed, view completion counts, and move activities back to the pending list.
- Synchronize the shared planner through Cloudflare D1 (full mode) or GitHub Discussion (simple mode).

**Simple mode**: Planner is shared across all users with the passcode.  
**Full mode**: Each family has an isolated planner; members see only their family's activities.

### Sound Space

1. Choose white, pink, or brown noise and a volume. Play until stopped, set a duration from 1 to 1,440 minutes, or choose a stop time for a sleep schedule. Bedtime is for reference only and does not automatically start playback.
2. Select **Start sound** to begin playback, or **Save settings** to keep the choices on this device. Starting also saves the settings; volume changes made during playback are saved too.

Sound can continue while switching between pages in FamilyHub, locking the screen, or switching families. It stops when you log out or close the app. Lock-screen media controls are available on supported devices. Keep the app open: browser or device power settings may interrupt playback or delay stopping, so test on your device. This feature is not an alarm.

On Safari, this audio stream may be silent or interrupted; WebKit has an [open issue with this playback path](https://bugs.webkit.org/show_bug.cgi?id=173863). Lock-screen playback has not been verified on an iPhone.

Settings are stored in the browser's local storage, not shared through the planner backend or cleared by logging out. Anyone using the same browser profile can access them; clearing browser storage removes them. The volume slider controls app volume, not measured sound level. The listening guide provides approximate room-noise references; use a sound level meter at the listening position rather than treating the slider as a dB meter.

## Tech Stack

- Vue 3
- Vite (with Vue DevTools plugin)
- Cloudflare Workers Static Assets
- Cloudflare Pages Functions (compiled as a Worker)
- Cloudflare D1 or GitHub GraphQL API for planner persistence
- Pinia
- Web Audio, HTML audio, and Media Session APIs
- ECMAScript modules (ESM)
- CSS

## Getting Started

### Requirements

- Node.js `>=22.12.0` (Node 26 LTS is the project default and is used by CI)
- npm

If you use nvm, run `nvm install && nvm use` from the project root to use the version in `.nvmrc`.

### Install

```sh
npm install
```

## Deployment Modes

FamilyHub supports two deployment modes. Choose the one that fits your needs and follow the local development and production deployment guides for that mode.

### Simple Mode (Default)

**Use this if**: You want a quick, low-maintenance setup with shared passcode authentication and GitHub Discussion storage.

#### Local Development

**Frontend Only**:

```sh
npm run dev
```

Vite will print the local development URL in the terminal. The frontend loads and renders, but authentication and planner sync are not available.

**Testing with Local Worker**:

1. Create a test GitHub repository and enable Discussions.
2. Create a fine-grained GitHub token with **Discussions: Read and write** permission for that repository.
3. Create `.dev.vars` in the project root:

```dotenv
DEPLOYMENT_MODE=simple
PLANNER_STORAGE=github
PASSCODE=your-local-passcode
SESSION_SECRET=generate-random-string-at-least-32-characters
GITHUB_TOKEN=your-test-token
GITHUB_OWNER=your-username
GITHUB_REPO=your-test-repo
DISCUSSION_CATEGORY=General
DISCUSSION_TITLE=FamilyHub Local Test
```

4. Build and run the Worker:

```sh
npm run build
npx wrangler dev
```

5. Open the printed local URL, sign in with your passcode, and test Activity Planner and Sound Space. Changes save to your test Discussion.

#### Production Deployment

1. **Create GitHub Discussion backend**:
   - Enable Discussions in your GitHub repository.
   - Create a fine-grained token with **Discussions: Read and write** permission.

2. **Configure Cloudflare Worker secrets** in the Cloudflare dashboard under **Workers & Pages → familyplanner → Settings → Variables and Secrets**:

   | Name | Type | Value |
   | --- | --- | --- |
   | `DEPLOYMENT_MODE` | Variable | `simple` |
   | `PLANNER_STORAGE` | Variable | `github` |
   | `PASSCODE` | Secret | Your chosen passcode (8+ characters) |
   | `SESSION_SECRET` | Secret | Random string (32+ characters) |
   | `GITHUB_TOKEN` | Secret | Your fine-grained GitHub token |
   | `GITHUB_OWNER` | Variable | Repository owner |
   | `GITHUB_REPO` | Variable | Repository name |
   | `DISCUSSION_CATEGORY` | Variable | Category name in Discussions |
   | `DISCUSSION_TITLE` | Variable | Reserved title for planner data |

3. **Build and deploy**:

```sh
npm run build
npx wrangler deploy
```

4. Visit your Worker URL and log in with the passcode. Activity Planner data saves to your GitHub Discussion.

**Security notes**:
- Discussion visibility follows the repository's visibility. Use a private repository if the planner data should not be public.
- Store production app credentials as Cloudflare secrets; never put them in code.
- Add a Cloudflare rate-limiting rule for `POST /api/auth/login` to limit passcode guessing.

### Full Mode (Multi-Tenant)

**Use this if**: You need email-based authentication, multiple families, family invitations, and isolated data for each family.

#### Keeping Local Dev and Production D1 Instances Separate

FamilyHub strictly isolates local development from production:

| Aspect | Local Development | Production |
| --- | --- | --- |
| **Config file** | `tests/fixtures/wrangler.accounts.jsonc` | `wrangler.jsonc` |
| **Database ID** | Dummy ID (`00000000-0000-0000-0000-000000000002`) | Your real Cloudflare D1 database ID |
| **Storage location** | Local filesystem: `.wrangler/state/v3/d1/` | Cloudflare remote D1 database |
| **Command flag** | `--local` | `--remote` |
| **Email service** | Simulated (logs to terminal) | Real Cloudflare Email Service |
| **Data persistence** | Ephemeral; cleared on rebuild | Persistent; backed up by Cloudflare |

**Key safety mechanisms**:
1. The local fixture uses a **dummy database ID** that cannot connect to Cloudflare
2. Local data is stored **only in `.wrangler/state/v3/d1/`** in the project (not on Cloudflare)
3. `--local` flag in commands explicitly targets only the local database
4. `--remote` flag in commands explicitly targets only the production database
5. The main `wrangler.jsonc` has your **real production database ID** and must never be used with `--local`
6. Never mix config files: always use `--config tests/fixtures/wrangler.accounts.jsonc` for local dev

#### Local Development

1. Build the app:

```sh
npm run build
```

2. Set up the migrations symlink (one-time):

```sh
cd tests/fixtures && ln -s ../../migrations migrations && cd ../..
```

3. Apply D1 migrations locally:

```sh
npx wrangler d1 migrations apply familyhub-accounts-local-test --local --config tests/fixtures/wrangler.accounts.jsonc
```

The local D1 instance is isolated: it uses a dummy database ID and stores data only in `.wrangler/state/v3/d1/` within the fixture directory. This database is **never** connected to Cloudflare and **never** touches production data.

4. Run the Worker with the full-mode fixture:

```sh
npx wrangler dev --config tests/fixtures/wrangler.accounts.jsonc --ip 127.0.0.1 --port 8891
```

5. Open the printed URL, sign up with a synthetic email (e.g., `test@example.com`). Wrangler logs the confirmation link to the terminal. Click it to verify and create a family.

6. Test inviting members, switching families, and Activity Planner data isolation.

**Important notes**:
- The fixture uses simulated email; check Wrangler logs for confirmation links.
- Local data is stored in `.wrangler/state/v3/d1/` and isolated from production. Each `npm run dev` starts fresh unless you preserve the `.wrangler` directory.
- Never use production database IDs in local configs. The fixture uses a dummy ID by design.

#### Production Deployment

1. **Create D1 database**:

```sh
npx wrangler d1 create familyhub-prod
```

2. **Add the database to `wrangler.jsonc`**:

```jsonc
"d1_databases": [
  {
    "binding": "familyhub",
    "database_name": "familyhub-prod",
    "database_id": "your-database-id-from-step-1"
  }
]
```

3. **Apply D1 migrations**:

```sh
npx wrangler d1 migrations apply familyhub-prod --remote
```

4. **Configure Cloudflare Email Service** (https://developers.cloudflare.com/email-service/get-started/send-emails/):
   - Onboard a sender domain.
   - Verify domain ownership.

5. **Configure Cloudflare Worker secrets** in the dashboard:

   | Name | Type | Value |
   | --- | --- | --- |
   | `DEPLOYMENT_MODE` | Variable | `full` |
   | `PLANNER_STORAGE` | Variable | `d1` |
   | `AUTH_MODE` | Variable | `accounts` |
   | `APP_ORIGIN` | Variable | `https://your-domain.com` (exact HTTPS origin) |
   | `EMAIL_FROM` | Variable | `noreply@your-domain.com` (address on your onboarded domain) |
   | `PASSCODE` | Secret | Local development passcode (not used in production, but required for config validation) |
   | `SESSION_SECRET` | Secret | Random string (32+ characters) |

6. **Add Email Service binding** in `wrangler.jsonc`:

```jsonc
"send_email": [
  { "name": "EMAIL" }
]
```

7. **Build and deploy**:

```sh
npm run build
npx wrangler deploy
```

8. Visit your Worker URL. The home page displays login/signup. Sign up with an email, confirm the link, and create your family.

**Security notes**:
- Configure Cloudflare WAF rate limiting for `/api/account` to prevent abuse.
- Use only HTTPS origins in production.
- Store all secrets in Cloudflare, never in code.

## Production Build

For testing a production build locally without deploying to Cloudflare:

```sh
npm run build
npm run preview
```

The build writes the frontend to `dist/` and compiles the Functions Worker to `.wrangler/functions/`. The Vite preview server does not run the Cloudflare Worker; use `npm run build && npx wrangler dev` for full testing with Worker functionality.

## Automatic Deployment

The GitHub Actions workflow at [`.github/workflows/deploy-cloudflare-workers.yml`](./.github/workflows/deploy-cloudflare-workers.yml) runs on every push to `main`. It installs the locked dependencies, runs the tests, builds the site and Worker bundle, then deploys the `familyplanner` Worker.

You can also run it manually from **GitHub → Actions → Deploy to Cloudflare Workers → Run workflow**. Enter a branch name, tag, or commit SHA in `source_ref`; manual runs upload that source as a Worker version without changing the production deployment. Visit the stable alias [manual-preview-familyplanner.geek-huqijun.workers.dev](https://manual-preview-familyplanner.geek-huqijun.workers.dev).

**Version URLs use the production Worker's variables, secrets, and bindings.** The preview version can read and write the configured production planner backend. Only upload trusted refs, and be aware that testing planner changes can change live data. The version URL is public when enabled in Cloudflare; the app's passcode gate still applies.

To create a GitHub Release after a successful production deployment, set `APP_VERSION` near the top of the workflow file (for example, `"1.0.0"`). The workflow creates a release titled `1.0.0` with the matching `1.0.0` tag, targeting the deployed commit. Leave it empty to disable release creation. Manual preview runs do not create releases, and an existing release with that version is left unchanged. The current workflow release version is `1.0.1`.

In the GitHub repository, open **Settings → Secrets and variables → Actions** and configure:

| Name | Type | Purpose |
| --- | --- | --- |
| `CLOUDFLARE_API_TOKEN` | Secret | Cloudflare API token with permission to edit Workers in the target account. |
| `CLOUDFLARE_ACCOUNT_ID` | Variable | Cloudflare account ID. |

## Tests

Run the Node test suite for authentication, feature flags, planner state and synchronization, activity editing, and sleep audio calculations with:

```sh
npm test
```

## Architecture

### Deployment modes

The app supports two deployment modes, controlled by `DEPLOYMENT_MODE` (defaults to `simple`):

**Simple mode** (`DEPLOYMENT_MODE=simple`):
- Shared passcode authentication
- Single planner shared by all users with the passcode
- Planner persisted in a GitHub Discussion (or memory-only for testing)
- No multi-tenant infrastructure
- Existing deployments default to this mode

**Full mode** (`DEPLOYMENT_MODE=full`):
- Email-based multi-tenant authentication via Cloudflare Email Service
- D1-backed account management with families, memberships, and invitations
- Each family has an isolated planner in D1
- Family members can be invited by email
- Support for multiple families per user
- Requires D1 and email service configuration

### Application structure

`src/App.vue` provides the app shell and client-side navigation. Both pages remain mounted when switching between them, so planner synchronization and sleep playback can continue. Separate Vite HTML entry points for `/`, `/planner/`, and `/sleep/` bootstrap this same app and support direct visits.

**Simple mode**: Renders the planner and sleep pages behind a passcode gate.
**Full mode**: Renders a home page for registration/login, family selection, and account management, then the planner and sleep pages for authenticated users.

### Planner

The app uses three Pinia stores:

- `TodoList` stores pending activities and their completion counts.
- `SpinList` stores the activity currently selected by the spinner.
- `CompletedList` stores completed activities and aggregate completion counts.

When an activity is selected and marked complete, it moves from pending activities to the completed list with its count incremented. Activities may then be moved back to the pending list with a `Move back` action, preserving their cumulative count. Planner changes are synced using optimistic updates with a 500ms debounce; stale-write protection returns HTTP 409 when another session has modified the data since the last load.

The Pages Functions are compiled into a Worker script.

**Simple mode**: Gates protected page assets behind the passcode session and reads/writes the configured backend (GitHub Discussion or memory). GitHub credentials remain server-side.

**Full mode**: Gates assets behind email authentication and D1 session validation. It reads/writes per-family planners in D1 using revision-checked updates; conflicts ask the user to reload the latest shared state. Families are strictly isolated: a user can only access planners for families they are a member of.

### Sound Space

Sound Space generates a continuous white, pink, or brown noise stream using Web Audio and plays it through an HTML audio element. The volume slider controls digital gain. Where supported, Media Session provides lock-screen controls and the Audio Session API requests background playback. A timed session ends after the chosen duration or at the next occurrence of the chosen stop time; browser throttling or suspension can delay that check. Settings are independent of planner synchronization and remain in local storage even when planner persistence is disabled.

## Project Structure

```text
index.html                   # Root entry point (redirects based on deployment mode)
planner/
└── index.html               # Direct entry point for /planner/
sleep/
└── index.html               # Direct entry point for /sleep/
src/
├── App.vue                  # App shell, navigation, authentication, and planner sync
├── main.js                  # Vue app bootstrap and Pinia plugin setup
├── assets/
│   ├── base.css             # Global CSS reset and typography defaults
│   └── main.css             # Shared colors, shadows, and page styling
├── components/
│   ├── AccountPanel.vue       # Login, registration, family management (full mode)
│   ├── TodoList.vue           # Pending activities panel with item count badge
│   ├── TodoListInput.vue      # Activity name input with duplicate prevention
│   ├── TodoListItem.vue       # Pending activity row with delete button and completion count
│   ├── Spinner.vue            # Weighted random spinner using inverse-count probability
│   └── CompletedList.vue      # Completed activities panel with move-back action
├── pages/
│   ├── HomePage.vue           # Home page with login, registration, family selection (full mode only)
│   ├── PlannerPage.vue        # Activity Planner page and sync status
│   └── SleepPage.vue          # Sound Space page and playback controls
├── stores/
│   ├── TodoList.js           # Pending activities store (CRUD operations)
│   ├── SpinList.js           # Selected spinner activity (single selection)
│   └── CompletedList.js      # Completed activities with aggregate counts
├── services/
│   ├── account.js            # Account API calls (registration, login, family management)
│   ├── plannerSync.js        # Offline planning, optimistic save, conflict resolution
│   └── sleepAudio.js         # Noise generation and wake-time calculation

functions/
├── _middleware.js            # Whole-site authentication gate with security headers
├── _lib/
│   ├── auth.js               # HMAC-SHA256 session token generation (simple mode)
│   ├── accounts.js           # Account management, email links, sessions, families (full mode)
│   ├── deployment-mode.js    # Deployment mode detection and validation
│   ├── feature-flags.js      # Feature switches (simple mode)
│   ├── github-discussion.js  # GitHub GraphQL API integration for persistent storage
│   ├── http.js               # JSON response helpers and error formatting
│   ├── d1-planner.js         # D1 planner read/write with revision control
│   └── planner-state.js      # Planner state validation and round-trip
└── api/
    ├── account.js            # Account registration, login, family, and invitation routes (full mode)
    ├── planner.js            # Planner load/save route (GET/PUT) with conflict handling
    └── auth/
        ├── login.js          # Passcode sign-in (simple mode)
        └── logout.js         # Session sign-out

tests/
├── accounts.test.js          # Account flow, families, invitations, session isolation
├── auth.test.js              # Session token, passcode login, middleware, route normalization
├── d1-planner.test.js        # D1 planner load/save, revision control, conflict handling
├── feature-flags.test.js     # Feature flag combinations and defaults
├── github-discussion.test.js # Discussion CRUD, stale-write rejection, error logging
├── planner-state.test.js     # Planner state validation, discussion round-trip, legacy handling
├── sleep.test.js             # Noise generation, wake time, and volume calculations
├── todo-list.test.js         # Activity editing and validation
└── fixtures/
    ├── wrangler.d1.jsonc     # Local D1 test configuration
    └── wrangler.accounts.jsonc # Local full-mode test configuration

public/                       # Favicons and other static assets

migrations/
├── 0001_planner_state.sql    # D1 schema: singleton planner (simple mode)
└── 0002_accounts_and_families.sql # D1 schema: accounts, families, and family planners (full mode)

scripts/
└── planner-backup.js         # Backup/restore utilities for GitHub and D1

vite.config.js                # Vite build config with app entry points and devtools plugin
.wrangler/functions/          # Built Worker functions (generated by npm run build)
wrangler.jsonc                # Cloudflare Worker and static asset configuration
.gitignore                    # Git ignore rules for local artifacts and generated files
```
