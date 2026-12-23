# AGENTS.md

## Environment & Shell Rules (macOS)
- OS is macOS (Apple Silicon): do NOT use `setsid` (not installed by default).
- Assume long-running dev/backend servers (`uvicorn`, `npm run dev`, watchers) are already running externally. If one needs to be started or restarted, give me the exact command to run in a separate Terminal tab instead of launching background daemons inside the sandbox.
- To check or free a stuck port on macOS: `lsof -iTCP:<port> -sTCP:LISTEN` and `lsof -tiTCP:<port> -sTCP:LISTEN | xargs kill -9`.
- Respect `pi-sandbox` boundaries and `pi-lens` build guards—do not attempt to bypass blocked commands; explain what is needed and ask me to run it if restricted.

## Search, Context & Token Discipline
- Use `pi-fff` / targeted searches (`grep`, `find`, specific line ranges) before reading whole large files.
- Keep responses concise and direct. Do not restate unchanged code or summarize entire files line by line.
- Avoid unnecessary tool calls or dynamic changes that churn the prompt prefix (keep `pi-cache-optimizer` KV cache hits high).
- Only use `pi-web-access` when checking up-to-date external docs, API signatures, or library changes—do not search for facts already in the repo.

## Editing & Verification
- Make minimal, surgical edits. Do not refactor unrelated code or add dependencies unless asked.
- After editing, check `pi-lens` diagnostics first to fix syntax, type, or lint issues immediately.
- Verify behavior with the narrowest relevant test command (e.g., a single test file) before running full suites.
- Never claim a fix works without verifying actual tool/command output.
- If a multi-file edit goes wrong, stop and tell me so I can use `/rewind` (`pi-rewind-hook`) cleanly rather than stacking speculative undo edits.

## Subagents (`pi-subagents`)
- Delegate sequentially (one subagent at a time) to avoid queuing concurrent requests on the local LM Studio server.
- Use `scout` for codebase lookup, `worker` for bounded edits, and `reviewer` for read-only diff review.
- Always pass the `git diff` directly to `reviewer` since it has no shell access.
