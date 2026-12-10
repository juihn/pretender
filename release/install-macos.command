#!/bin/bash
# install-macos.command - release 폴더의 가장 최근 날짜 폴더(yyMMddE)에서 Pretender 폰트를 설치한다.
# 현재 사용자용 설치: ~/Library/Fonts
# Finder에서 더블클릭하거나 터미널에서 `bash install-macos.command`로 실행한다.
# PRETENDER_DRYRUN=1 이면 설치하지 않고 할 일만 보여준다.

set -euo pipefail
cd "$(dirname "$0")"
DRYRUN="${PRETENDER_DRYRUN:-}"
FONT_DIR="$HOME/Library/Fonts"

LABELS=("Pretender + Pretender TF (줄간격 1.193)" "PretenderSL + PretenderSL TF (줄간격 1.080)")
STEMS=("Pretender PretenderTF" "PretenderSL PretenderSLTF")
PATTERNS=('^Pretender( TF)?( [0-9]+)? (Regular|Bold)\.ttf$' '^PretenderSL( TF)?( [0-9]+)? (Regular|Bold)\.ttf$')

latest=""
for d in [0-9][0-9][0-9][0-9][0-9][0-9]*/; do
    [ -d "$d" ] && latest="${d%/}"      # 글로브는 이름순이라 마지막이 가장 최근
done
if [ -z "$latest" ]; then
    echo "release 폴더에 yyMMddE 형식의 날짜 폴더가 없습니다: $(pwd)"
    exit 1
fi

echo "Pretender 폰트 설치 - $latest"
echo
for i in 0 1; do echo "  $((i + 1))) ${LABELS[$i]}"; done
echo
read -r -p "설치할 번호 (1, 2 또는 12, Enter = 취소): " answer

picked=()
[[ "$answer" == *1* ]] && picked+=(0)
[[ "$answer" == *2* ]] && picked+=(1)
if [ ${#picked[@]} -eq 0 ]; then
    echo "취소했습니다."
    exit 0
fi

work="$(mktemp -d)"
trap 'rm -rf "$work"' EXIT
[ -z "$DRYRUN" ] && mkdir -p "$FONT_DIR"

installed=0
for i in "${picked[@]}"; do
    echo
    echo "== ${LABELS[$i]}"

    # 이전에 설치한 이 패밀리 파일을 정리 (이름이 바뀐 파일이 남지 않도록)
    if [ -d "$FONT_DIR" ]; then
        for f in "$FONT_DIR"/*.ttf; do
            [ -e "$f" ] || continue
            name="$(basename "$f")"
            if [[ "$name" =~ ${PATTERNS[$i]} ]]; then
                if [ -n "$DRYRUN" ]; then echo "  [dry-run] 이전 파일 제거: $name"; else rm -f "$f"; fi
            fi
        done
    fi

    for stem in ${STEMS[$i]}; do
        zip=""
        for z in "$latest"/"$stem"-[0-9][0-9][0-9][0-9].[0-9][0-9].[0-9][0-9].zip; do
            [ -e "$z" ] && zip="$z"
        done
        if [ -z "$zip" ]; then echo "  $stem zip이 없습니다."; continue; fi
        dest="$work/$stem"
        mkdir -p "$dest"
        if command -v ditto >/dev/null 2>&1; then ditto -x -k "$zip" "$dest"; else unzip -q -o "$zip" -d "$dest"; fi
        while IFS= read -r -d '' ttf; do
            name="$(basename "$ttf")"
            if [ -n "$DRYRUN" ]; then
                echo "  [dry-run] 설치: $name"
            else
                cp -f "$ttf" "$FONT_DIR/$name"
                echo "  설치: $name"
            fi
            installed=$((installed + 1))
        done < <(find "$dest" -name '*.ttf' -print0 | sort -z)
    done
done

echo
echo "완료: 폰트 ${installed}개 ($latest). 실행 중인 앱은 다시 시작해야 새 폰트가 보일 수 있습니다."
