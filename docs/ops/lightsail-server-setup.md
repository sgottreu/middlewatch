# Lightsail server setup

How to build a new Ubuntu Lightsail server where several Claude Code agents work at once, steered from the laptop, the phone or claude.ai/code, or run headless from scripts. This is the server Dockyard runs on.

The full guide, with every command, lives in two places. Use one of them when you build; this page is the summary.

- Claude doc: [Claude Code on Lightsail: Multi-Agent Setup Guide](https://claude.ai/artifact/YLoA23xL6N6Td3uMiN3MBv) (Nov 28, 2026)
- Repo copy: [`docs/ops/lightsail-server-setup.md`](https://github.com/sgottreu/dockyard-game/blob/docs/server-setup/docs/ops/lightsail-server-setup.md) in `sgottreu/dockyard-game`, branch `docs/server-setup`

To add another repo to a server that's already built, see [Adding a new repo to the Lightsail server](new-repo-on-lightsail.md).

## Steps

| § | Step | What it decides |
|---|---|---|
| 0 | Choose how you'll sign in | Subscription login (`/login`) for agents you steer yourself and for Remote Control, which doesn't accept API keys. A Console API key (`ANTHROPIC_API_KEY`) only for unattended `claude -p --bare` jobs or the Agent SDK. |
| 1 | Create the instance | Ubuntu 24.04 LTS, 8 GB RAM for parallel agents (4 GB is the minimum), a static IP, SSH (22) open only to your IP, automatic snapshots. A `claude-box` Host entry in the laptop's `~/.ssh/config`. |
| 2 | Prepare the OS | `git tmux curl build-essential jq unzip bubblewrap socat`, a 4 GB swap file, timezone America/Chicago, and whatever toolchains the repos need. |
| 3 | Add the `agent` user | A non-root user with no passwordless sudo, and a `claude-agent` Host entry on the laptop. Everything after this runs as `agent`. Keep `~/.aws` and personal SSH keys off this user. |
| 4 | Install Claude Code | Native installer from `claude.ai/install.sh` (read it first), then `claude doctor`. |
| 5 | Log in | `claude` prints a login URL; approve it on the laptop and paste the code back. Trust the project folder in that first session. |
| 6 | Get code onto the box | Clone into `~/src`, one deploy key and SSH host alias per repo. Set the global git name and email. Add `.claude/worktrees/` to `.gitignore`. |
| 7 | Permissions and sandbox | `~/.claude/settings.json` with deny rules (`.env`, `secrets/`, `~/.ssh`, the credentials file, force pushes), `disableBypassPermissionsMode`, the sandbox on with `failIfUnavailable`, and agent teams enabled. Check with `/sandbox`. |
| 8 | Run agents | Pick one or more patterns (below). |
| 9 | Optional: Claude Desktop over SSH | Code tab → New environment → SSH → `claude-agent`, then pick `~/src/<repo>`. |
| 10 | Verify | Run the checklist below. |

## Ways to run several agents

- **A. Remote Control server** (the place to start): in tmux, `claude remote-control --name lightsail-<repo> --spawn worktree --capacity 6`. Each session gets its own worktree; 4 to 6 sessions is about right on 8 GB.
- **B. tmux and worktrees:** one `claude -w <name>` per tmux window, when you want to SSH in and watch each agent.
- **C. Agent teams** (experimental): ask one session to build a team; a lead agent coordinates the teammates.
- **D. Subagents:** reusable roles in `<repo>/.claude/agents/*.md`.
- **E. Headless jobs:** cron scripts running `claude -p --bare` with the API key set only inside the script.

## Checklist

- `claude doctor` is clean and `/sandbox` shows the sandbox is on.
- `/status` shows your subscription for interactive use; the API key appears only in headless scripts.
- Remote Control sessions show up at claude.ai/code, and two sessions make two worktrees (`git worktree list`).
- Asking Claude to read `.env` is refused.
- `free -h` stays healthy with your target number of agents running.
- The Lightsail firewall shows only port 22, limited to your IP.

## Gotchas

- An `ANTHROPIC_API_KEY` set globally quietly takes over from the subscription, and every token is billed.
- Remote Control won't start if `CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC` is set, or if `ANTHROPIC_BASE_URL` points at a host that isn't Anthropic's.
- Test suites use far more RAM than Claude does. Lower `--capacity` before paying for a bigger plan.
- Old worktrees pile up: run `git worktree prune` and delete stale `worktree-*` branches.
- A reboot ends the tmux sessions, so restart Remote Control afterwards (or run it as a systemd user service with `loginctl enable-linger agent`).
