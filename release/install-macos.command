#!/bin/bash
# install-macos.command - installs Pretender fonts from the latest dated folder (yyMMddE) next to this script.
# Installs for the current user: ~/Library/Fonts
# Double-click it in Finder, or run `bash install-macos.command` in Terminal.
# With PRETENDER_DRYRUN=1 it only shows what it would do.

set -euo pipefail
cd "$(dirname "$0")"
DRYRUN="${PRETENDER_DRYRUN:-}"
FONT_DIR="$HOME/Library/Fonts"

LABELS=("Pretender + Pretender TF (line height 1.193)" "PretenderSL + PretenderSL TF (line height 1.080)")
STEMS=("Pretender PretenderTF" "PretenderSL PretenderSLTF")
PATTERNS=('^Pretender( TF)?( [0-9]+)? (Regular|Bold)\.ttf$' '^PretenderSL( TF)?( [0-9]+)? (Regular|Bold)\.ttf$')

latest=""
for d in [0-9][0-9][0-9][0-9][0-9][0-9]*/; do
    [ -d "$d" ] && latest="${d%/}"      # globs sort by name, so the last one is the latest
done
if [ -z "$latest" ]; then
    echo "No dated folder (yyMMddE) found in: $(pwd)"
    exit 1
fi

echo "Pretender font installer - $latest"
echo
for i in 0 1; do echo "  $((i + 1))) ${LABELS[$i]}"; done
echo
read -r -p "Choose 1, 2 or 12 (Enter = cancel): " answer

picked=()
[[ "$answer" == *1* ]] && picked+=(0)
[[ "$answer" == *2* ]] && picked+=(1)
if [ ${#picked[@]} -eq 0 ]; then
    echo "Cancelled."
    exit 0
fi

work="$(mktemp -d)"
trap 'rm -rf "$work"' EXIT
[ -z "$DRYRUN" ] && mkdir -p "$FONT_DIR"

installed=0
for i in "${picked[@]}"; do
    echo
    echo "== ${LABELS[$i]}"

    # Remove this set's previously installed files (so no renamed leftovers remain)
    if [ -d "$FONT_DIR" ]; then
        for f in "$FONT_DIR"/*.ttf; do
            [ -e "$f" ] || continue
            name="$(basename "$f")"
            if [[ "$name" =~ ${PATTERNS[$i]} ]]; then
                if [ -n "$DRYRUN" ]; then echo "  [dry-run] Remove old file: $name"; else rm -f "$f"; fi
            fi
        done
    fi

    for stem in ${STEMS[$i]}; do
        zip=""
        for z in "$latest"/"$stem"-[0-9][0-9][0-9][0-9].[0-9][0-9].[0-9][0-9].zip; do
            [ -e "$z" ] && zip="$z"
        done
        if [ -z "$zip" ]; then echo "  $stem zip not found."; continue; fi
        dest="$work/$stem"
        mkdir -p "$dest"
        if command -v ditto >/dev/null 2>&1; then ditto -x -k "$zip" "$dest"; else unzip -q -o "$zip" -d "$dest"; fi
        while IFS= read -r -d '' ttf; do
            name="$(basename "$ttf")"
            if [ -n "$DRYRUN" ]; then
                echo "  [dry-run] Install: $name"
            else
                cp -f "$ttf" "$FONT_DIR/$name"
                echo "  Installed: $name"
            fi
            installed=$((installed + 1))
        done < <(find "$dest" -name '*.ttf' -print0 | sort -z)
    done
done

echo
echo "Done: ${installed} font(s) ($latest). Restart running apps to see the new fonts."
