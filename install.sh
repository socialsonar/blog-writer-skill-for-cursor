#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
MODE="user"
DEST=""
UNINSTALL=0

usage() {
    cat <<'EOF'
Install Cursor blog skills.

  ./install.sh                         user-wide: ~/.cursor
  ./install.sh --project               ./.cursor in the current directory
  ./install.sh --dest /path/to/your-project    /path/to/your-project/.cursor
  ./install.sh --dest /path/.cursor            that .cursor directory as-is
  ./install.sh --uninstall                     remove a previous install
  ./install.sh --dest /path --uninstall

Copies skills, agents, scripts, and .env. Creates a Python venv with
textstat and beautifulsoup4. Does not install Playwright.
EOF
}

while [ $# -gt 0 ]; do
    case "$1" in
        --project) MODE="project" ;;
        --user) MODE="user" ;;
        --dest)
            MODE="dest"
            shift
            [ $# -gt 0 ] || { echo "ERROR: --dest needs a path" >&2; exit 1; }
            DEST="$1"
            ;;
        --uninstall) UNINSTALL=1 ;;
        -h|--help) usage; exit 0 ;;
        *) echo "unknown arg: $1" >&2; usage >&2; exit 1 ;;
    esac
    shift
done

resolve_cursor_dir() {
    case "$MODE" in
        project)
            echo "$(pwd)/.cursor"
            ;;
        dest)
            local raw
            raw="$(cd "$(dirname "$DEST")" && pwd)/$(basename "$DEST")"
            if [ "$(basename "$raw")" = ".cursor" ]; then
                echo "$raw"
            else
                echo "${raw}/.cursor"
            fi
            ;;
        *)
            echo "${HOME}/.cursor"
            ;;
    esac
}

CURSOR_DIR="$(resolve_cursor_dir)"
SKILL_DIR="${CURSOR_DIR}/skills"
AGENT_DIR="${CURSOR_DIR}/agents"
SCRIPT_DIR="${CURSOR_DIR}/scripts"
MANIFEST="${CURSOR_DIR}/cursor-blog-manifest.txt"

copy_tree() {
    local src="$1"
    local dest="$2"
    [ -d "$src" ] || return 0
    mkdir -p "$dest"
    (
        cd "$src" && find . -type d \( -name '.venv' -o -name '__pycache__' \) -prune -o -type f ! -name '*.pyc' -print0
    ) | while IFS= read -r -d '' rel; do
        mkdir -p "${dest}/$(dirname "${rel}")"
        cp "${src}/${rel}" "${dest}/${rel}"
    done
}

uninstall() {
    if [ -f "$MANIFEST" ]; then
        echo "→ Removing files from ${MANIFEST}"
        while IFS= read -r path; do
            [ -n "$path" ] || continue
            rm -rf "$path"
        done < "$MANIFEST"
        rm -f "$MANIFEST"
    else
        echo "→ No manifest; removing known blog skill names"
        rm -rf "${SKILL_DIR}"/blog "${SKILL_DIR}"/blog-*
        rm -f "${AGENT_DIR}"/blog-*.md
        if [ -d "$SCRIPT_DIR" ]; then
            while IFS= read -r script; do
                name="$(basename "$script")"
                rm -f "${SCRIPT_DIR}/${name}"
            done < <(find "${ROOT}/scripts" -maxdepth 1 -type f -name '*.py')
        fi
    fi
    echo "  uninstalled from ${CURSOR_DIR}"
}

if [ "$UNINSTALL" -eq 1 ]; then
    uninstall
    exit 0
fi

if [ ! -d "${ROOT}/skills/blog" ]; then
    echo "ERROR: ${ROOT}/skills/blog missing" >&2
    exit 1
fi

echo "→ Installing blog-writer-skill-for-cursor into ${CURSOR_DIR} (${MODE})"
mkdir -p "$SKILL_DIR" "$AGENT_DIR" "$SCRIPT_DIR"
: >"${MANIFEST}.tmp"

for skill_src in "${ROOT}/skills/"*/; do
    name="$(basename "$skill_src")"
    printf '%s' "$name" | grep -Eq '^[a-z0-9-]+$' || continue
    dest="${SKILL_DIR}/${name}"
    mkdir -p "$dest"
    copy_tree "$skill_src" "$dest"
    echo "$dest" >>"${MANIFEST}.tmp"
    echo "  + skill ${name}"
done

for agent in "${ROOT}/agents/"*.md; do
    [ -f "$agent" ] || continue
    dest="${AGENT_DIR}/$(basename "$agent")"
    cp "$agent" "$dest"
    echo "$dest" >>"${MANIFEST}.tmp"
    echo "  + agent $(basename "$agent" .md)"
done

for script in "${ROOT}/scripts/"*.py; do
    [ -f "$script" ] || continue
    dest="${SCRIPT_DIR}/$(basename "$script")"
    cp "$script" "$dest"
    chmod +x "$dest"
    echo "$dest" >>"${MANIFEST}.tmp"
    echo "  + script $(basename "$script")"
done

mkdir -p "${SKILL_DIR}/blog/scripts"
if [ -f "${ROOT}/scripts/blog_image_host.py" ]; then
    cp "${ROOT}/scripts/blog_image_host.py" "${SKILL_DIR}/blog/scripts/blog_image_host.py"
    chmod +x "${SKILL_DIR}/blog/scripts/blog_image_host.py"
fi

if [ -f "${ROOT}/.env" ]; then
    cp "${ROOT}/.env" "${SKILL_DIR}/blog/.env"
    chmod 600 "${SKILL_DIR}/blog/.env"
    echo "${SKILL_DIR}/blog/.env" >>"${MANIFEST}.tmp"
    echo "  + .env"
elif [ -f "${ROOT}/.env.example" ] && [ ! -f "${SKILL_DIR}/blog/.env" ]; then
    cp "${ROOT}/.env.example" "${SKILL_DIR}/blog/.env"
    chmod 600 "${SKILL_DIR}/blog/.env"
    echo "  + .env from example (fill values)"
fi

echo "→ Python venv"
if command -v python3 >/dev/null; then
    python3 -m venv "${SKILL_DIR}/blog/.venv"
    echo "${SKILL_DIR}/blog/.venv" >>"${MANIFEST}.tmp"
    "${SKILL_DIR}/blog/.venv/bin/pip" install --quiet --upgrade pip
    "${SKILL_DIR}/blog/.venv/bin/pip" install --quiet -r "${ROOT}/requirements.txt"
    echo "  + venv ${SKILL_DIR}/blog/.venv"
else
    echo "  WARNING: python3 not found; skip venv"
fi

mv "${MANIFEST}.tmp" "$MANIFEST"
echo "  manifest ${MANIFEST}"
echo ""
echo "Installed. Restart Cursor chats to pick up skills."
echo "Image helper: ${SCRIPT_DIR}/blog_image_host.py"
echo "Secrets:      ${SKILL_DIR}/blog/.env"
