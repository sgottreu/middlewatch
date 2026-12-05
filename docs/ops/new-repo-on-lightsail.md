# Adding a new repo to the Lightsail server

How to let the Claude agents on the existing Lightsail server work on another GitHub repo. To build a server from scratch, see [Lightsail server setup](lightsail-server-setup.md).

The source for this page lives in two places:

- Claude doc: [Adding a New Repo to the Lightsail Agent Server](https://claude.ai/artifact/LNPb5oTuZsdLYGNhCbh7Q4) (Dec 4, 2026)
- Repo copy: [`docs/ops/new-project-on-server.md`](https://github.com/sgottreu/dockyard-game/blob/docs/server-setup/docs/ops/new-project-on-server.md) in `sgottreu/dockyard-game`, branch `docs/server-setup`

Each repo gets its own deploy key and its own SSH host alias, because GitHub won't accept the same deploy key on two repos. Dockyard's remote follows this pattern: `git@github-dockyard:sgottreu/dockyard-game.git`.

Do every step yourself in a terminal, as the `agent` user on the server. Claude's sandbox can't read or write `~/.ssh`, so an agent can't do them for you. In the commands, replace `NEWREPO` with the repo's name on GitHub and `newrepo` with a short alias (Dockyard uses `dockyard`).

## 1. Make a deploy key

```bash
ssh-keygen -t ed25519 -f ~/.ssh/deploy_newrepo -N "" -C "lightsail-newrepo"
cat ~/.ssh/deploy_newrepo.pub
```

## 2. Add the key on GitHub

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

## 4. Test the key and clone into `~/src`

```bash
ssh -T git@github-newrepo     # expect: "Hi sgottreu/NEWREPO! You've successfully authenticated…"
git clone git@github-newrepo:sgottreu/NEWREPO.git ~/src/NEWREPO
```

An empty repo clones fine. The git name and email are already set globally on the server. If agents will use worktrees, keep them out of commits:

```bash
cd ~/src/NEWREPO && echo '.claude/worktrees/' >> .gitignore
```

## 5. Connect it in Claude

In the Claude desktop app's Code tab, start a new session on the same SSH environment and pick `/home/agent/src/NEWREPO` as the folder. Trust the folder when asked the first time.

## 6. Check

- `git -C ~/src/NEWREPO remote -v` shows `git@github-newrepo:sgottreu/NEWREPO.git`.
- `git -C ~/src/NEWREPO fetch` works without asking for a password.
- A new Claude session opens in the folder.
