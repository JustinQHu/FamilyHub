## Delegation
- Decide whether to delegate before you read any code.
- Broad searches (where something is handled, every caller of a function): launch a `scout`.
- A change that touches more than three files: launch a `worker` with the goal; don't read those files first.
- Independent parts: one subagent each, launched in parallel.
- A quick lookup in one file or a one-line edit: do it yourself.
- Don't redo a subagent's work to check it; read only the lines its report cites.
- You keep the decisions and write the final answer.




## Shell Tool Rules (macOS)
- NEVER use `hypa_shell` for `uvicorn`, `npm run dev`, `nohup`, or any background/long-running process—its pipe wrapper will hang waiting for EOF.
- Always use the built-in `bash` tool for servers, watchers, and background commands (or ask me to run them in a separate Terminal tab).
- Do NOT use `setsid` (it does not exist on macOS by default). To detach a background server via `bash`, drop `--reload` and close all inherited file descriptors:
  `nohup <cmd> </dev/null >/tmp/<name>.log 2>&1 &`
- Use `hypa_shell` only for short, foreground commands that exit cleanly (tests, builds, linters, `git diff`, `grep`).
- When stopping a stuck server on a port, use `lsof -tiTCP:<port> -sTCP:LISTEN | xargs kill -9`.
