# To remove

These moved to the ops repo (`sgottreu/middlewatch-ops`, `~/src/ops` on the server) on
2026-12-11. Delete them here once the ops repo is pushed, then delete this file.

| Here | Now in ops |
| --- | --- |
| `docs/ops/lightsail-server-setup.md` | `docs/lightsail-server-setup.md` |
| `docs/ops/new-repo-on-lightsail.md` | `docs/new-repo-on-lightsail.md` (paths updated) |
| `scripts/lightsail/start-agents.sh` | `scripts/start-agents.sh` (replaced by the newer `~/agents` version) |
| `scripts/env-to-1password.sh` | `scripts/env-to-1password.sh` |

Also tidy when you delete them:

- `.gitignore`: the `env-manifest.txt` / `env-review.txt` lines (the ops repo ignores them now).
- `WIKI.html`: the `ops/` entries and the "`docs/ops/` covers the Lightsail agent server" line. Regenerate it rather than hand-editing.
- `docs/ops/` and `scripts/lightsail/` folders, once empty.

Outside the repo (on the server, not tracked anywhere):

- `~/agents/repos.txt` and `~/agents/start-agents.sh`: replaced by `~/src/ops/repos.txt` and `~/src/ops/scripts/start-agents.sh`.
- `~/agents/repo-inventory.jsontmux`: empty file, a stray from a typo.
- `~/dispatch/`: empty; the dispatcher now runs in `~/src/ops/dispatch`.
