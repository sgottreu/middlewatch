#!/usr/bin/env bash
# env-to-1password.sh — back up local env and config files to 1Password in two steps.
#
# Step 1, scan: search folders for env/YAML files and write a manifest you can edit.
#   ./env-to-1password.sh scan ~/src ~/work
#   ./env-to-1password.sh scan --pattern='*.toml' --pattern='credentials*' ~/src
#   Writes ./env-manifest.txt (or --manifest=FILE). One path per line.
#   Delete a line, or put # in front of it, to leave that file out.
#
# Step 2, review: sort the manifest into LIKELY SECRET / MAYBE / CONFIG.
#   ./env-to-1password.sh review
#   Writes ./env-review.txt with key NAMES only, never values, so it is safe to share with Claude.
#
# Step 3, upload: send every path still in the manifest to 1Password.
#   ./env-to-1password.sh upload                    # dry run: shows what would happen
#   ./env-to-1password.sh upload --apply            # actually uploads
#   ./env-to-1password.sh upload --apply --vault="Dev Secrets" --manifest=my-list.txt
#
# Each file becomes one Document item titled "<hostname>:<path from your home folder>",
# e.g. "laptop:src/dockyard-game/.env", tagged "env-backup" and the hostname.
# Running upload again replaces the contents of items that already exist.
#
# Needs for upload: the 1Password CLI (op), signed in. Easiest is turning on
# "Integrate with 1Password CLI" in the 1Password desktop app's Developer settings.

set -euo pipefail

MODE="${1:-}"; shift || true
VAULT="Env Backups"
TAG="env-backup"
HOST="$(hostname -s)"
MANIFEST="./env-manifest.txt"
REPORT="./env-review.txt"
APPLY=0
MAX_BYTES=1048576   # skip anything over 1 MB; real env and config files are tiny
ROOTS=()
PATTERNS=('.env' '.env.*' '*.env' '*.yaml' '*.yml' '*.cfg' '*.json' '.secrets*')
# JSON and YAML files that are never secrets; left out of the scan to keep the manifest short
NOISE=(package.json package-lock.json 'tsconfig*.json' 'jsconfig*.json' composer.json composer.lock
       '.eslintrc*' '.prettierrc*' 'babel.config.json' '.babelrc' 'renovate.json' '*.schema.json'
       '.pre-commit-config.yaml' 'docker-compose*.yml' 'docker-compose*.yaml' 'pnpm-lock.yaml'
       'mkdocs.yml' '.gitlab-ci.yml' 'Chart.yaml' 'project.json' 'manifest.json' 'settings.json'
       'extensions.json' 'launch.json' 'tasks.json' 'appsettings.Development.json')
SKIP_DIRS=(node_modules .git .venv venv __pycache__ .cache Library .Trash .npm .cargo .rustup dist build .terraform vendor)

for arg in "$@"; do
  case "$arg" in
    --apply)      APPLY=1 ;;
    --vault=*)    VAULT="${arg#--vault=}" ;;
    --manifest=*) MANIFEST="${arg#--manifest=}" ;;
    --pattern=*)  PATTERNS+=("${arg#--pattern=}") ;;
    -h|--help)    sed -n '2,24p' "$0"; exit 0 ;;
    *)            ROOTS+=("$arg") ;;
  esac
done

usage() { sed -n '2,24p' "$0"; exit 1; }

scan() {
  [ "${#ROOTS[@]}" -eq 0 ] && ROOTS=("$HOME")

  local prune=() names=() first=1
  for d in "${SKIP_DIRS[@]}"; do
    [ $first -eq 1 ] && first=0 || prune+=(-o); prune+=(-name "$d")
  done
  first=1
  for p in "${PATTERNS[@]}"; do
    [ $first -eq 1 ] && first=0 || names+=(-o); names+=(-name "$p")
  done
  local noise=()
  for p in "${NOISE[@]}"; do noise+=(! -name "$p"); done
  prune+=(-o -path '*/.github/*' -o -name .vscode -o -name .idea -o -name coverage -o -name .next)

  {
    echo "# env-to-1password manifest — made $(date '+%Y-%m-%d %H:%M') on $HOST"
    echo "# Searched: ${ROOTS[*]}"
    echo "# Delete a line or put # in front of it to leave that file out, then run: upload"
    echo
    find "${ROOTS[@]}" \
      \( -type d \( "${prune[@]}" \) -prune \) -o \
      \( -type f \( "${names[@]}" \) \
         ! -name '*.example' ! -name '*.sample' ! -name '*.template' ! -name '*.dist' "${noise[@]}" \
         -size -"$((MAX_BYTES / 1024))"k ! -empty -print \) 2>/dev/null | sort
  } > "$MANIFEST"

  local n; n=$(grep -cv '^\s*\(#\|$\)' "$MANIFEST" || true)
  echo "Found $n file(s). Manifest written to $MANIFEST"
  echo "Next: $0 review   (sorts the list into likely secrets and plain config)"
}

# Writes a redacted report: for each file in the manifest, its key NAMES with values hidden,
# and a guess of "likely secret", "maybe" or "config". Safe to share with Claude: no values leave the file.
review() {
  [ -f "$MANIFEST" ] || { echo "No manifest at $MANIFEST. Run: $0 scan <folders>"; exit 1; }
  command -v python3 >/dev/null || { echo "review needs python3"; exit 1; }
  python3 - "$MANIFEST" "$REPORT" "$HOME" <<'PY'
import os, re, shlex, sys
manifest, report, home = sys.argv[1], sys.argv[2], sys.argv[3]
SECRET_KEY = re.compile(r'(pass(word|wd)?|secret|token|api[_-]?key|access[_-]?key|private[_-]?key|'
                        r'client[_-]?secret|auth|credential|cred|dsn|conn(ection)?[_-]?str|webhook|'
                        r'signing|encryption|salt|session[_-]?key|bearer|cookie)', re.I)
SECRET_VAL = re.compile(r'(-----BEGIN [A-Z ]*PRIVATE KEY|AKIA[0-9A-Z]{16}|gh[pousr]_[A-Za-z0-9]{20,}|'
                        r'github_pat_|xox[baprs]-|sk-[A-Za-z0-9_-]{20,}|AIza[0-9A-Za-z_-]{30,}|'
                        r'eyJ[A-Za-z0-9_-]{10,}\.|://[^/\s:@]+:[^@\s]+@)')
KEY_LINE = re.compile(r'^\s*(?:export\s+)?"?([A-Za-z_][\w.-]*)"?\s*[:=]')
rows = []
for raw in open(manifest, encoding='utf-8', errors='replace'):
    path = raw.strip()
    if not path or path.startswith('#'):
        continue
    path = os.path.expanduser(path)
    if not os.path.isfile(path):
        rows.append((path, 'missing', [], 0, 0)); continue
    keys, hits_k, hits_v = [], 0, 0
    try:
        text = open(path, encoding='utf-8', errors='replace').read()
    except OSError:
        rows.append((path, 'unreadable', [], 0, 0)); continue
    for line in text.splitlines():
        found = re.findall(r'"([A-Za-z_][\w.-]*)"\s*:', line)
        m = KEY_LINE.match(line)
        if m and m.group(1) not in found:
            found.insert(0, m.group(1))
        for k in found:
            flag = bool(SECRET_KEY.search(k))
            hits_k += flag
            keys.append(k + (' *' if flag else ''))
        if SECRET_VAL.search(line):
            hits_v += 1
    name = os.path.basename(path)
    if hits_v or (hits_k and name.startswith('.env')) or hits_k >= 2:
        verdict = 'LIKELY SECRET'
    elif hits_k or name.startswith('.env') or name.endswith('.env'):
        verdict = 'MAYBE'
    else:
        verdict = 'CONFIG'
    rows.append((path, verdict, keys, hits_k, hits_v))
order = {'LIKELY SECRET': 0, 'MAYBE': 1, 'CONFIG': 2, 'missing': 3, 'unreadable': 3}
rows.sort(key=lambda r: (order[r[1]], r[0]))
with open(report, 'w', encoding='utf-8') as out:
    out.write('# env-to-1password review: key names only, no values. * = key name looks secret.\n')
    out.write('# Verdicts are a guess from key names and value patterns. Check before trusting.\n\n')
    for path, verdict, keys, hk, hv in rows:
        extra = f'   # {hv} line(s) with secret-shaped values' if hv else ''
        out.write(f'[{verdict}]{extra}\n')
        out.write(f'cat {shlex.quote(os.path.abspath(path))}\n')
        if keys:
            shown = ', '.join(keys[:40]) + (f', ... +{len(keys)-40} more' if len(keys) > 40 else '')
            out.write(f'#   keys: {shown}\n')
        out.write('\n')
counts = {}
for r in rows: counts[r[1]] = counts.get(r[1], 0) + 1
print('Review written to', report)
print('  ' + ', '.join(f'{v}: {n}' for v, n in sorted(counts.items(), key=lambda x: order[x[0]])))
PY
  echo "Comment out the CONFIG lines you don't want in $MANIFEST, or attach $REPORT in the Claude chat"
  echo "to go through it together. Then run: $0 upload"
}

upload() {
  [ -f "$MANIFEST" ] || { echo "No manifest at $MANIFEST. Run: $0 scan <folders>"; exit 1; }

  if [ "$APPLY" -eq 1 ]; then
    command -v op >/dev/null || { echo "1Password CLI (op) not found. Install it first."; exit 1; }
    op whoami >/dev/null 2>&1 </dev/null || { echo "Not signed in. Run: op signin"; exit 1; }
    if ! op vault get "$VAULT" >/dev/null 2>&1 </dev/null; then
      echo "Creating vault \"$VAULT\""
      op vault create "$VAULT" >/dev/null </dev/null
    fi
  fi

  local created=0 updated=0 missing=0 planned=0
  while IFS= read -r line || [ -n "$line" ]; do
    file="${line#"${line%%[![:space:]]*}"}"; file="${file%"${file##*[![:space:]]}"}"
    [ -z "$file" ] || [ "${file:0:1}" = "#" ] && continue
    file="${file/#\~/$HOME}"
    if [ ! -f "$file" ]; then echo "missing, skipped: $file"; missing=$((missing + 1)); continue; fi

    title="$HOST:${file#"$HOME"/}"
    if [ "$APPLY" -eq 0 ]; then
      echo "would upload: $title"; planned=$((planned + 1)); continue
    fi
    if op document get "$title" --vault "$VAULT" >/dev/null 2>&1 </dev/null; then
      op document edit "$title" "$file" --vault "$VAULT" >/dev/null </dev/null
      echo "updated: $title"; updated=$((updated + 1))
    else
      op document create "$file" --title "$title" --vault "$VAULT" --tags "$TAG,$HOST" >/dev/null </dev/null
      echo "created: $title"; created=$((created + 1))
    fi
  done < "$MANIFEST"

  echo
  if [ "$APPLY" -eq 0 ]; then
    echo "Dry run: $planned file(s) would go to \"$VAULT\", $missing missing. Add --apply to upload."
  else
    echo "Done: $created created, $updated updated, $missing missing, in vault \"$VAULT\"."
  fi
}

case "$MODE" in
  scan)   scan ;;
  review) review ;;
  upload) upload ;;
  *)      usage ;;
esac
