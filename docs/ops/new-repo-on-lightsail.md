# Adding a new repo to the Lightsail server

How to let the Claude agents on the existing Lightsail server work on another GitHub repo. To build a server from scratch, see [Lightsail server setup](lightsail-server-setup.md).

The source for this page lives in two places:

- Claude doc: [Adding a New Repo to the Lightsail Agent Server](https://claude.ai/artifact/LNPb5oTuZsdLYGNhCbh7Q4) (Dec 4, 2026; updated Dec 9, 2026)
- Repo copy: [`docs/ops/new-project-on-server.md`](https://github.com/sgottreu/dockyard-game/blob/docs/server-setup/docs/ops/new-project-on-server.md) in `sgottreu/dockyard-game`, branch `docs/server-setup`

Each repo gets its own GitHub deploy key and its own SSH host alias, because GitHub won't accept the same deploy key on two repos. Dockyard's remote follows this pattern: `git@github-dockyard:sgottreu/dockyard-game.git`.

Run everything as the `agent` user on the server, in a terminal. Claude's sandbox can't read or write `~/.ssh`, so do these steps yourself.

In the commands below, replace `NEWREPO` with the repo's name on GitHub and `newrepo` with a short alias (Dockyard uses `dockyard`).

Scripts that go with this doc, in this repo:

- `scripts/lightsail/start-agents.sh` → copy to `~/bin/start-agents.sh` on the server (section 8).
- `scripts/env-to-1password.sh` → backs up local `.env` and config files to 1Password (To do, at the end).

## 1. Make a deploy key for the repo

```bash
ssh-keygen -t ed25519 -f ~/.ssh/deploy_newrepo -N "" -C "lightsail-newrepo"
cat ~/.ssh/deploy_newrepo.pub
```

## 2. Add the key to GitHub

In the repo, go to **Settings → Deploy keys → Add deploy key** and paste the public key. Tick **Allow write access** if agents will push branches.

## 3. Add an SSH host alias

```bash
cat >> ~/.ssh/config <<'EOF'

Host github-newrepo
  HostName github.com
  User git
  IdentityFile ~/.ssh/deploy_newrepo
  IdentitiesOnly yes
EOF
chmod 600 ~/.ssh/config
```

## 4. Test the key and clone

```bash
ssh -T git@github-newrepo
```

You should see "Hi sgottreu/NEWREPO! You've successfully authenticated…".

```bash
git clone git@github-newrepo:sgottreu/NEWREPO.git ~/src/NEWREPO
```

An empty repo clones fine. The git name and email are already set globally on the server, so commits are attributed the same way as Dockyard's.

If agents will use worktrees, keep them out of commits:

```bash
cd ~/src/NEWREPO && echo '.claude/worktrees/' >> .gitignore
```

## 5. Connect it in Claude

In the Claude desktop app's Code tab, start a new session on the same SSH environment and pick `/home/agent/src/NEWREPO` as the folder. Trust the folder when asked the first time.

## 6. Check

- `git -C ~/src/NEWREPO remote -v` shows `git@github-newrepo:sgottreu/NEWREPO.git`.
- `git -C ~/src/NEWREPO fetch` works without asking for a password.
- A new Claude session opens in the folder.

## 7. Keep agents running without your laptop

Run Claude on the server inside tmux, not in your laptop's SSH session. tmux keeps the session alive after you close the laptop or lose the connection. Use your normal subscription login; no API key is needed for sessions you steer yourself.

Start Remote Control for the repo in its own tmux window:

```bash
tmux new -s agents -n newrepo        # first repo; later repos: tmux new-window -t agents -n newrepo
cd ~/src/NEWREPO
claude remote-control --name lightsail-newrepo --spawn worktree --capacity 2
# detach: Ctrl-b d     reattach later: tmux attach -t agents
```

- `--spawn worktree` gives every new session its own git worktree, so agents never edit the same files.
- `--capacity` caps how many sessions this repo can run at once.
- Open claude.ai/code or the Claude mobile app from any device, pick `lightsail-newrepo`, and start sessions there.
- If you stop it with Ctrl-C, running the same command in the same folder within about 4 hours resumes its sessions.
- If your login expires, sessions stop until you run `/login` on the server again.

## 8. Run several repos at once

Give each repo one tmux window and one Remote Control name, and split the server's memory between them. On 8 GB, keep the total capacity across all repos at 4 to 6 sessions.

Keep every repo in one file, `~/agents/repos.txt`. The start-up script and the dispatcher (section 11) both read it, so adding a repo means adding one line.

```text
# ~/agents/repos.txt   folder|alias|capacity|what it is
dockyard-game|dockyard|3|The Dockyard game
NEWREPO|newrepo|2|<one line on what it is>
```

The alias becomes the tmux window name and the Remote Control name (`lightsail-dockyard`). Capacity is how many sessions that repo can run at once.

**Bootstrap the file from GitHub.** Rather than typing it, pull every repo's details with the research token (section 11, step 1) and have Claude draft the file. Run this yourself, in a terminal, so the token never enters a Claude session:

```bash
mkdir -p ~/agents
GH_TOKEN="$(cat ~/.config/gh-research-token)" gh repo list sgottreu --limit 200 \
  --json name,url,description,primaryLanguage,defaultBranchRef,isPrivate,pushedAt \
  > ~/agents/repo-inventory.json
```

Then, in the `lightsail-dispatch` session, say: "Read ~/agents/repo-inventory.json and draft repos.txt lines for the repos I've pushed to this year, as ~/dispatch/repos-draft.txt. Use the repo name as the alias and capacity 2." Keep the lines you want, then move it into place:

```bash
mv ~/dispatch/repos-draft.txt ~/agents/repos.txt
```

A repo only works once it has a deploy key and is cloned to `~/src` (steps 1 to 4 at the top), so run those for each repo you keep.

To bring the dispatcher and every repo up with one command, and again after a reboot, copy `scripts/lightsail/start-agents.sh` from this repo to `~/bin/start-agents.sh` on the server:

```bash
mkdir -p ~/bin && cp start-agents.sh ~/bin/start-agents.sh
chmod +x ~/bin/start-agents.sh
(crontab -l 2>/dev/null; echo "@reboot /home/agent/bin/start-agents.sh") | crontab -
```

Each window ends in `exec bash`, which keeps it open if Claude exits, so you can read the error. Switch between repo windows with Ctrl-b then the window number.

## 9. Coordinate which agent does what

The rule that keeps agents from colliding: one task, one session, one branch. Worktrees enforce the branch part; the files below handle the rest.

**Shared rules for every repo.** Put conventions that apply everywhere in `~/.claude/CLAUDE.md` on the server: how to name branches, that agents open a PR instead of pushing to main, how to report when done.

```markdown
# ~/.claude/CLAUDE.md
- Work only on the issue you were given. If told "take the next ready issue", run
  gh issue list --label agent:ready --state open and take the oldest.
- Claim it first: gh issue edit N --remove-label agent:ready --add-label agent:working,
  then comment with your session name.
- One branch per issue, named issue-N-short-name. Never push to main.
- Open a PR with "Fixes #N" in the body.
- If you are blocked, comment the question on the issue and stop.
```

**Rules for one repo.** Put build, test and layout notes in `~/src/NEWREPO/CLAUDE.md` and commit it, so every session on that repo starts with the same context.

**GitHub issues as the queue.** Each repo's open issues labeled `agent:ready` are its to-do list, and `agent:working` shows what's claimed. Section 11 sets this up and has the dispatcher create the issues for you.

**Roles inside a repo.** Define reusable specialists in `.claude/agents/`, such as a test writer or a reviewer. A session hands work to them automatically or when you name them.

```markdown
# ~/src/NEWREPO/.claude/agents/reviewer.md
---
name: reviewer
description: Reviews a branch's diff against main for bugs and missing tests. Use before opening a PR.
tools: Read, Grep, Glob, Bash
---
Review the diff, list problems by severity, and do not edit files.
```

**One lead with helpers.** For a bigger job in one repo, ask a single session to spin up an agent team (one on the API, one on tests, one reviewing). The lead splits the work and merges results. Teams use more tokens.

**Work that spans two repos.** Keep it as two sessions, one per repo, each with its own issue. If one session really needs to read the other repo, start it with `--add-dir ~/src/OTHERREPO`.

**You are the merge point.** Agents open PRs; you review and merge. Two agents never share a branch.

## 10. Check what's running

| Command | Shows |
| --- | --- |
| `tmux ls` | Whether the agents session is up |
| `tmux attach -t agents` | Each repo's window and its Remote Control output |
| `git -C ~/src/NEWREPO worktree list` | One worktree per active session |
| `free -h` | Memory left; under 1 GB free means lower capacity |
| claude.ai/code or the mobile app | Every session, grouped by Remote Control name |

Clean up finished worktrees with `git worktree prune` after their PRs merge.

## 11. Dispatch agent

The dispatcher is a Remote Control session you talk to from your phone. It turns what you say into a GitHub issue on the right repo, filled in from that repo's issue template and labeled `agent:ready`. Worker sessions then take ready issues one at a time. The dispatcher never edits code.

To talk to it, open `lightsail-dispatch` in the Claude mobile app and tap the microphone on your phone's keyboard to dictate. It reads each issue back before creating it, so a misheard word gets caught.

### One-time setup

**1. Give the server GitHub API access with two tokens.** Deploy keys only cover git, not issues or PRs. Create two fine-grained personal access tokens in GitHub (Settings → Developer settings → Fine-grained tokens). Both can use **All repositories**, so new repos are covered without a new token. Set an expiry and a reminder to renew.

| Token | Used by | Permissions | Stored as |
| --- | --- | --- | --- |
| Work | Dispatcher creating issues, workers opening PRs | Issues: read and write · Pull requests: read and write · Contents: read-only | The `gh` login |
| Research | Listing and reading your repos, the repo-list bootstrap in section 8 | Contents: read-only, nothing else | `~/.config/gh-research-token`, only used through `GH_TOKEN` |

Pushing code still goes through each repo's deploy key, so neither token can write code. As the `agent` user:

```bash
gh --version || echo "install it as ubuntu: sudo apt -y install gh"

# Work token becomes the default gh login
gh auth login --with-token < ~/gh-work-token.txt && rm ~/gh-work-token.txt
gh auth status

# Research token is kept separate and only used on request
mkdir -p ~/.config && mv ~/gh-research-token.txt ~/.config/gh-research-token
chmod 600 ~/.config/gh-research-token
```

The first time a session runs `gh`, approve `api.github.com` when the sandbox asks.

**2. Add labels and an issue template to each repo.**

```bash
cd ~/src/NEWREPO
gh label create agent:ready --color 0E8A16 --description "Ready for an agent"
gh label create agent:working --color FBCA04 --description "An agent has claimed it"
mkdir -p .github/ISSUE_TEMPLATE
```

```markdown
# ~/src/NEWREPO/.github/ISSUE_TEMPLATE/agent-task.md
---
name: Agent task
about: Work for a Claude agent
labels: agent:ready
---
## Goal

## Details

## Done when
- [ ]

## Notes and open questions
```

Commit and push the template so it also shows in GitHub's own issue form.

**3. Give the dispatcher its own folder.** Not `~/src`: Claude reads every `CLAUDE.md` in the parent folders, so a dispatcher file there would leak into every worker.

```markdown
# ~/dispatch/CLAUDE.md
You are the dispatcher. You turn my requests into GitHub issues. You never change code.

Repos: read ~/agents/repos.txt (folder|alias|capacity|what it is) before every request.
GitHub owner: sgottreu. The folder is the repo name.

For each request:
1. Pick the repo. If it is unclear, ask me.
2. Split it into tasks small enough for one session and one PR.
3. Read ~/src/<repo>/.github/ISSUE_TEMPLATE/agent-task.md and fill every section from what I said.
   Don't invent requirements; put anything unclear under "Notes and open questions".
4. Read each issue back to me in two or three sentences and wait for "go".
5. Create it: gh issue create --repo sgottreu/<repo> --title "..." --body-file <file> --label agent:ready
6. Reply with the issue number and link.

When I ask for status, list open agent:ready and agent:working issues for every repo.
```

**4. Start it.** The start-up script in section 8 launches it in the `dispatch` window. To start it by hand:

```bash
mkdir -p ~/dispatch
tmux new-window -t agents -n dispatch "cd ~/dispatch && claude remote-control --name lightsail-dispatch --spawn same-dir --capacity 1; exec bash"
```

**What the dispatcher needs, and what it doesn't.** It needs `~/agents/repos.txt` and the one `gh` login from step 1. It does not need your deploy keys: workers push over each repo's SSH alias, and keys never go in `repos.txt`, any `CLAUDE.md` or an issue.

**When you add another repo later:** finish steps 1 to 6 at the top of this doc, add the repo to the GitHub token's repository list, create its labels and template (step 2 here), and add one line to `~/agents/repos.txt`. Restart with `tmux kill-session -t agents && ~/bin/start-agents.sh` to launch its window.

### Day to day

1. **Ask.** In the app, open `lightsail-dispatch` and say what you want: "Dockyard: the save screen freezes on a second save. Find the cause, fix it, add a test." Say "go" after it reads the issue back.
2. **Assign.** Open that repo's Remote Control name and start a session with "Take the next ready issue" or "Take issue 12". Start sessions one at a time so two don't grab the same issue.
3. **Review.** Each worker opens a PR that says "Fixes #N". Merging it closes the issue.
4. **Check in.** Ask the dispatcher "What's the status across repos?"

## To do

- [ ] Go through the local environment (`.env`) files and add their secrets to 1Password. Use `scripts/env-to-1password.sh`: `scan <folders>`, then `review` (writes `env-review.txt` with key names only, each file as a `cat` command), trim `env-manifest.txt`, then `upload --apply`.
