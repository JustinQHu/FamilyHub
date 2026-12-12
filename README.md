# FamilyHub

FamilyHub is a responsive Vue app with two features: **Activity Planner**, a shared activity picker, and **Sound Space**, a device-local background-noise player for focus, relaxation, and sleep.

It supports two **deployment modes** that control authentication and data persistence:

- **Simple mode** (`DEPLOYMENT_MODE=simple`): Shared passcode protection and planner data persisted in a GitHub Discussion. This is the default and preserves existing deployments.
- **Full mode** (`DEPLOYMENT_MODE=full`): Multi-tenant email authentication, family management, invitations, and planner data persisted in Cloudflare D1. Families and their data are isolated. Each user can create or join families and manage multiple planners.

Switch modes by setting `DEPLOYMENT_MODE` and redeploying. Existing simple-mode deployments and their GitHub Discussion data remain unaffected until an explicit cutover. Full mode requires D1, Cloudflare Email Service, and account infrastructure; simple mode works with just a passcode and optional GitHub integration.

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

### Development

```sh
npm run dev
```

> Vite alone does not run the authentication or planner API. To test those features, use [Run Locally with Workers](#run-locally-with-workers). For a local-only frontend, temporarily disable both switches in [`feature-flags.js`](./functions/_lib/feature-flags.js); planner changes then last only until reload. Restore the desired switches before deploying.

Vite will print the local development URL in the terminal.

### Production Build

```sh
npm run build
```

The build writes the frontend to `dist/` and compiles the Functions Worker to `.wrangler/functions/`.

### Preview a Production Build

```sh
npm run preview
```

The Vite development server and preview server do not run the Cloudflare Worker. When enabled, the passcode gate and planner sync are provided by the Worker deployment.

## Cloudflare Workers Setup

The app is deployed as a Cloudflare Worker named `familyplanner`, with Vite's output in `dist/` served as static assets. The existing Worker name is retained after the FamilyHub rename to preserve the deployment. The build compiles the `functions/` routes into a Worker script. Wrangler runs the Worker before serving assets so both app pages and their bundles stay protected.

The Worker name is set in [`wrangler.jsonc`](./wrangler.jsonc). If your existing Worker uses a different name, change it there before deploying. Manual workflow runs upload a version of the existing `familyplanner` Worker and expose it at the `manual-preview-familyplanner` Version URL.

### Planner Storage

The app supports two backends for planner data:

| Mode | Backend | Configuration | Use Case |
| --- | --- | --- | --- |
| Simple | GitHub Discussion | `PLANNER_STORAGE=github` | Existing deployments; shared passcode access only. |
| Full | Cloudflare D1 | `PLANNER_STORAGE=d1` and `DEPLOYMENT_MODE=full` | Multi-tenant production; email authentication, family isolation, and persistent data. |

**D1 and storage mode**: D1 must be explicitly bound, initialized, and selected; there is no automatic migration or fallback if D1 is unavailable. Invalid configuration and uninitialized databases result in an error.

**GitHub Discussion (simple mode)**:

The existing deployment remains on GitHub until an explicit [D1 cutover](#migrate-to-d1) is completed. D1 stores the whole planner snapshot and a revision in one row. Sound Space settings remain local to each browser.

### GitHub Discussion (Simple Mode)

For simple mode, planner data is stored in a GitHub Discussion in the repository.

1. Enable Discussions for the repository and create or select the configured category.
2. Create a fine-grained GitHub token scoped to that repository with **Discussions: Read and write** permission.
3. Configure the following under the Cloudflare Worker's **Settings → Variables and Secrets**:

| Name | Type | Purpose |
| --- | --- | --- |
| `PASSCODE` | Secret | Shared passcode; use at least 8 characters. |
| `SESSION_SECRET` | Secret | Random signing key; use at least 32 characters. |
| `GITHUB_TOKEN` | Secret | Fine-grained token with Discussion read/write permission. |
| `GITHUB_OWNER` | Variable | Repository owner or organization. |
| `GITHUB_REPO` | Variable | Repository name. |
| `DISCUSSION_CATEGORY` | Variable | Exact Discussion category name. |
| `DISCUSSION_TITLE` | Variable | Exact title reserved for planner data. |

On first load, the app creates a Discussion with the configured title if one does not already exist. It stores pending activities, completed activities/counts, and the spinner's selected activity as JSON in the Discussion body.

**Migration notes**:
- Existing FamilyPlanner data remains compatible; keep your current Discussion title to retain it.
- For a new installation, use a new title (for example, `FamilyHub Data`) rather than reusing a legacy Discussion.
- If the app reports that the configured Discussion has content but no FamilyHub JSON block, it found an existing Discussion but cannot recognize its body. Set `DISCUSSION_TITLE` to a new, unused title, or migrate the Discussion body to the FamilyHub planner JSON format.

**Security**:
- Discussion visibility follows the repository's visibility. Use a private repository if the planner data should not be public.
- Store production app credentials as Cloudflare secrets; never put them in Vite environment variables or frontend code.
- Add a Cloudflare rate-limiting rule for `POST /api/auth/login` to limit passcode guessing.

### Full Mode (Account Mode) Setup

**Full mode** is an explicit opt-in that requires D1, Cloudflare Email Service, and email configuration. It does not automatically transfer existing simple-mode (GitHub) planner data. Set `DEPLOYMENT_MODE=full` to enable it.

#### Prerequisites and configuration

1. Create a D1 database and configure it in `wrangler.jsonc` (see [Migrate to D1](#migrate-to-d1)).
2. Configure [Cloudflare Email Service](https://developers.cloudflare.com/email-service/get-started/send-emails/) with an onboarded sender domain.
3. Add the following to `wrangler.jsonc`:
   ```jsonc
   "send_email": [{ "name": "EMAIL" }],
   "vars": {
     "DEPLOYMENT_MODE": "full",
     "PLANNER_STORAGE": "d1",
     "AUTH_MODE": "accounts",
     "APP_ORIGIN": "https://your-domain.example",
     "EMAIL_FROM": "noreply@your-domain.example"
   }
   ```
   - `APP_ORIGIN`: The exact public HTTPS origin, with no path.
   - `EMAIL_FROM`: An address on your onboarded email domain.

#### Deployment workflow

1. **Rehearse** the full procedure using synthetic data and separate D1 and Worker resources.
2. **Apply D1 migrations**:
   ```sh
   npx wrangler d1 migrations apply familyhub --remote
   ```
   Back up the entire database before applying. Applying the account schema does not change the existing singleton planner or select full mode.
3. **Freeze writes** to the existing simple-mode backend until cutover is verified. Block users, pause deployments, and ensure in-flight saves complete.
4. **(Optional) Import existing data** from GitHub to D1 using the [backup and import scripts](#backup-and-restore). Data import is optional; full mode can start fresh.
5. **Deploy** with the configuration above. Configure Cloudflare WAF rate limiting and abuse protection for `/api/account` before opening public registration.
6. **Verify**: Sign in with the owner's email, confirm the link, and create the family. Verify planner load/save and family isolation.
7. **Reopen clients** after the freeze so they reload the current state.

#### User flow

- **New users**: Visit `/` to sign up with an email. Confirm the link and create a family.
- **Existing users**: Sign in with email and confirm the link.
- **Family invitations**: Owners can invite members by email. Invitations expire in 7 days. Members join the family and access its planner.
- **Sessions**: Sessions expire after 7 days. Logging out revokes the current session.
- **Multiple families**: Users can create or join multiple families and switch between them. Each family has its own planner.

Email links are single-use: sign-in links expire in 15 minutes. The app shows the email address before confirming. The existing planner backup utility exports one planner, **not** accounts, memberships, invitations, or sessions. Set up and rehearse a protected whole-database backup/recovery process for full mode; D1 Time Travel restoration overwrites the target database. Treat email addresses and backup files as private data.

#### Isolated full-mode development

The checked-in [local fixture](./tests/fixtures/wrangler.accounts.jsonc) uses a dummy D1 ID and simulated email; it does not send actual email. Its `APP_ORIGIN` is `http://127.0.0.1:8891`. Wrangler logs simulated email content or file paths; those links grant sign-in access, so use synthetic addresses and keep logs and files private.

```sh
npm run build
npx wrangler d1 migrations apply familyhub-accounts-local-test --local --config tests/fixtures/wrangler.accounts.jsonc
npx wrangler dev --config tests/fixtures/wrangler.accounts.jsonc --ip 127.0.0.1 --port 8891
```

Open the printed URL, request a link for a synthetic address, and use the simulated message to confirm it. Do not use the production `wrangler.jsonc` for isolated tests: its D1 binding is remote.

### Migrate to D1

These are manual production operations, not part of deployment. First rehearse them with test data and a separate test database. You need Cloudflare account access with D1 and Worker permissions and Node.js. The database, binding, migration, and restore of real data have not been performed by this repository.

1. Create a D1 database, then add its actual ID to the existing [`wrangler.jsonc`](./wrangler.jsonc) as a top-level property, preserving the other properties:

   ```sh
   npx wrangler d1 create familyhub-planner
   ```

   ```jsonc
   "d1_databases": [
     {
       "binding": "DB",
       "database_name": "familyhub-planner",
       "database_id": "REPLACE_WITH_CREATED_DATABASE_ID"
     }
   ]
   ```

   Apply the schema to that database. Keep `PLANNER_STORAGE` unset or `github` for now; deploying the binding alone does not migrate data or change the backend.

   ```sh
   npx wrangler d1 migrations apply familyhub-planner --remote
   ```

2. Freeze **all planner writes** until cutover is verified: block users and all deployed versions or other clients that can write, pause automatic deployments, and do not edit the Discussion directly. Make sure in-flight saves have finished. The export is a point-in-time snapshot, not continuous replication.

3. Store the existing `GITHUB_TOKEN`, `GITHUB_OWNER`, `GITHUB_REPO`, `DISCUSSION_CATEGORY`, and `DISCUSSION_TITLE` in a private environment file outside the repository. Create a private backup directory, replace `/path/to/private-backups` and the environment-file path below with your actual paths, and use new filenames. The export is read-only and refuses a missing or ambiguous Discussion; it does not create one. Review and retain the original backup securely.

   ```sh
   umask 077
   set -o noclobber
   node --env-file=/path/to/private-migration.env scripts/planner-backup.js export-github /path/to/private-backups/github.json
   node scripts/planner-backup.js prepare-import /path/to/private-backups/github.json /path/to/private-backups/import.sql
   npx wrangler d1 execute familyhub-planner --remote --file=/path/to/private-backups/import.sql
   npx wrangler d1 execute familyhub-planner --remote --json --command="SELECT state_json, updated_at FROM planner_state WHERE id = 1" > /path/to/private-backups/import-result.json
   node scripts/planner-backup.js verify-d1 /path/to/private-backups/import-result.json /path/to/private-backups/github.json
   ```

   Run and check each command before continuing. Import is insert-only and fails if a planner already exists; it does not overwrite existing data. Stop on any error or mismatch. The SQL, query results, and JSON backups contain private planner data: keep them outside the repository with restricted access, protect copies and retention, and never commit or share them.

4. Verify recovery into a **separate** database using [Backup and restore](#backup-and-restore), without touching the imported production database. Once the comparison succeeds, add `"PLANNER_STORAGE": "d1"` under `vars` in [`wrangler.jsonc`](./wrangler.jsonc), preserving any existing variables, and deploy the Worker with the `DB` binding. Verify the app loads the imported activities, performs a save, and still shows it after reloading. Then lift the write freeze and resume deployment.

   Reopen all clients after the freeze so they reload the current revision. Preview versions use the production Worker's bindings, so keep them from writing during migration too. Once D1 accepts writes, the GitHub Discussion is stale: switching back without migrating later changes would lose them. Preserve the pre-cutover backup and plan a separate reconciliation before any rollback.

### Backup and restore

Take regular private exports of D1, and verify recovery into a separate database. Use the same private-directory and new-filename precautions as above:

```sh
umask 077
set -o noclobber
npx wrangler d1 execute familyhub-planner --remote --json --command="SELECT state_json, updated_at FROM planner_state WHERE id = 1" > /path/to/private-backups/d1-result.json
node scripts/planner-backup.js export-d1 /path/to/private-backups/d1-result.json /path/to/private-backups/d1-backup.json
```

For a restore drill, create a **different** D1 database, add it as another entry in `d1_databases` with a different binding and its actual database ID, and apply the schema to it. Then import and compare the backup, replacing `familyhub-restore` with that database's name:

```sh
npx wrangler d1 migrations apply familyhub-restore --remote
node scripts/planner-backup.js prepare-import /path/to/private-backups/d1-backup.json /path/to/private-backups/restore.sql
npx wrangler d1 execute familyhub-restore --remote --file=/path/to/private-backups/restore.sql
npx wrangler d1 execute familyhub-restore --remote --json --command="SELECT state_json, updated_at FROM planner_state WHERE id = 1" > /path/to/private-backups/restore-result.json
node scripts/planner-backup.js verify-d1 /path/to/private-backups/restore-result.json /path/to/private-backups/d1-backup.json
```

Keep the original database and backup intact during the drill. To recover service from an older backup, first freeze writes, preserve the current database, restore and verify a separate database, then switch the production `DB` binding to that verified database and redeploy. Explicitly account for changes made since the backup; restoring an older snapshot loses those changes unless reconciled. Invalidate existing sessions (rotate `SESSION_SECRET`) and require clients to log in and reload before resuming writes, so stale browser state cannot overwrite the restored snapshot.

Cloudflare D1 Time Travel can also restore a database, but restoration overwrites its current state. Consult [Cloudflare's Time Travel documentation](https://developers.cloudflare.com/d1/reference/time-travel/) and retain an independent backup; prefer rehearsing recovery in a separate database.

### Local D1 testing

This uses only an isolated local database and synthetic data; it does not use or change the production D1 database or GitHub Discussion. The fixture's database ID is local-only and must not be used in production. Commands below require a fresh `empty-planner.sql` path:

```sh
npm run build
npx wrangler d1 migrations apply familyhub-local-test --local --config tests/fixtures/wrangler.d1.jsonc
node scripts/planner-backup.js prepare-empty /path/to/private-backups/empty-planner.sql
npx wrangler d1 execute familyhub-local-test --local --config tests/fixtures/wrangler.d1.jsonc --file=/path/to/private-backups/empty-planner.sql
npx wrangler dev --config tests/fixtures/wrangler.d1.jsonc --var PASSCODE:local-test-password --var SESSION_SECRET:local-test-session-secret-32-characters
```

Open the printed local URL, sign in with `local-test-password`, add a synthetic activity, and reload to check persistence. The insert intentionally fails if the local planner has already been initialized. The sample credentials are only for local testing.

### Run Locally with Workers

For the GitHub backend, use Wrangler to test the full app locally. Unlike `npm run dev`, Wrangler serves the built Vite site and runs the compiled `functions/` routes as a Worker. For isolated D1 testing instead, see [Local D1 testing](#local-d1-testing).

1. Use a **test GitHub repository** with Discussions enabled. Create the category you plan to configure and a fine-grained token with **Discussions: Read and write** permission for that repository. Local saves update the real Discussion.
2. Create `.dev.vars` in the project root with local-only values:

   ```dotenv
   PASSCODE="choose-a-local-passcode"
   SESSION_SECRET="paste-a-random-secret-of-at-least-32-characters"
   GITHUB_TOKEN="your-test-repository-token"
   GITHUB_OWNER="your-github-owner"
   GITHUB_REPO="your-test-repository"
   DISCUSSION_CATEGORY="General"
   DISCUSSION_TITLE="FamilyHub Local Test"
   ```

   Choose a passcode of at least 8 characters. Generate a unique session secret locally (for example, with `openssl rand -base64 32`) and replace the example value. `.dev.vars` is gitignored; do not commit or share it.
3. Build the site and start the local Worker runtime from the project root:

   ```sh
   npm run build
   npx wrangler dev
   ```

   Open the local URL printed by Wrangler and log in with the passcode.
4. Open Activity Planner, add or complete an activity, then reload the page to confirm it was saved to the test Discussion. Use the menu to switch to Sound Space, and **Log out** to return to the login page.

Run `npm run build` again after changing frontend files so Wrangler serves the latest `dist/` output and Worker bundle. Stop Wrangler with Ctrl+C. Do not use a production repository or token for local testing.

The site checks a signed, eight-hour, `HttpOnly` session before serving the app at `/`, `/planner/`, and `/sleep/` and its app files. The login page uses the shared passcode; there are no individual accounts. The **Log out** button ends the session and returns to the login page. Planner data is loaded before editing is enabled, and load/save errors are shown in the app rather than silently falling back to an old local copy.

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

The existing Pages configuration and secrets are separate from Workers. Copy the app's `PASSCODE`, `SESSION_SECRET`, `GITHUB_TOKEN`, and Discussion settings into the Worker settings before switching traffic; do not put them in the GitHub Actions workflow. Keep the Pages project available until the Worker deployment and runtime settings have been verified.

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
