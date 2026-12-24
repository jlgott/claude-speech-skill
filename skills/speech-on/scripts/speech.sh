#!/usr/bin/env bash
# Find a Python and run speech.py with it. Always exits 0: a failing pre-run
# command would stop the skill from loading.
case "$(uname -s)" in
    MINGW* | MSYS* | CYGWIN*) ;;
    *) echo "WINDOWS ONLY: this skill works on Windows (with Git Bash) only."; exit 0 ;;
esac

script="$(dirname "${BASH_SOURCE[0]}")/speech.py"
config="${CLAUDE_CONFIG_DIR:-$HOME/.claude}/speech-config.json"

# First choice: the venv of the configured talkback.
talkback=$(sed -n 's/.*"talkback": *"\([^"]*\)".*/\1/p' "$config" 2>/dev/null)
python=("$talkback/.venv/Scripts/python.exe")

if [ -z "$talkback" ] || ! "${python[@]}" -c "" >/dev/null 2>&1; then
    uv=$(command -v uv || command -v "$HOME/.local/bin/uv")
    if [ -z "$uv" ]; then
        echo "SETUP NEEDED"
        echo "uv is not installed, so the search for talkback and holdsay has not run."
        exit 0
    fi
    # Never download anything here: the user has not been asked yet.
    python=("$uv" run --no-project --no-python-downloads --python ">=3.11" python)
    if ! "${python[@]}" -c "" >/dev/null 2>&1; then
        echo "SETUP NEEDED"
        echo "uv found no Python 3.11 or newer (uv: $uv)."
        exit 0
    fi
fi

"${python[@]}" "$script" "$@" || echo "speech.py $1 did not succeed."
exit 0
