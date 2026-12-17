#!/bin/bash
# Moves every path in a list file to the Trash, so each can be put back.
# Usage: bash trash.sh <list file, one full path per line>
# Never deletes for good. Root-owned items open a Mac password box: he types it.
# Refuses client project folders, renders and anything running now. CODE and the brain folder are allowed (his words 5 Nov 2026).
L="$1"
[ -f "$L" ] || { echo "List file not found: $L"; exit 1; }
H="$HOME"
PROCS="$(ps -axo command=)"  # read once, before any grep, so grep never matches itself
GO="$(mktemp -t trashgo)"; : > "$GO"; refused=0; links=0
while IFS= read -r p; do
  [ -z "$p" ] && continue
  # His keep file (his words 21 Nov 2026): refuse it and any folder that holds it. macOS names ignore case.
  KEEP_ISO="$(printf '%s' "$H/Desktop/Path_Finder_26_1_10_TNT.iso" | tr '[:upper:]' '[:lower:]')"
  lp="$(printf '%s' "${p%/}" | tr '[:upper:]' '[:lower:]')"
  if [ "$lp" = "$KEEP_ISO" ] || [ "${KEEP_ISO#"$lp"/}" != "$KEEP_ISO" ]; then
    refused=$((refused+1)); echo "REFUSED (his keep file, Path_Finder ISO): $p"; continue
  fi
  case "$p" in
    *"/OLD VERSIONS"*|*"/4_RENDERS/"*)
      refused=$((refused+1)); echo "REFUSED (render): $p"; continue ;;
    "$H/Desktop/PERSONAL PROJECT/CODE/"*|"$H/Desktop/Claude/"*) ;;
    "$H/Desktop/PERSONAL PROJECT/"*|/Volumes/*)
      refused=$((refused+1)); echo "REFUSED (client project folder): $p"; continue ;;
  esac
  # An app or file still running from this path stays (SKILL rule 8, 9 Dec 2026)
  if printf '%s\n' "$PROCS" | grep -qF -- "$p/" || printf '%s\n' "$PROCS" | grep -qxF -- "$p"; then
    refused=$((refused+1)); echo "REFUSED (running now): $p"; continue
  fi
  if [ -L "$p" ]; then
    # Finder would follow the link and trash its target: move the link itself
    t="$H/.Trash/$(basename "$p") link $(date +%H.%M.%S)"
    mv -n "$p" "$t" && links=$((links+1))
    continue
  fi
  printf '%s\n' "$p" >> "$GO"
done < "$L"
AS="$(mktemp -t trash).applescript"
cat > "$AS" <<'EOF'
on run argv
  set ok to 0
  repeat with p in argv
    try
      with timeout of 600 seconds
        tell application "Finder" to delete (POSIX file (p as text) as alias)
      end timeout
      set ok to ok + 1
    end try
  end repeat
  return ok
end run
EOF
# 40 paths per Finder call: fast, and one bad path loses one batch at most
tr '\n' '\0' < "$GO" | xargs -0 -n 40 osascript "$AS" 2>/dev/null | awk '{s+=$1} END{print "moved to Trash:", s+0}'
echo "links moved: $links, refused: $refused"
left=0
while IFS= read -r p; do [ -n "$p" ] && [ -e "$p" ] && { left=$((left+1)); echo "STILL IN PLACE: $p"; }; done < "$GO"
echo "still in place: $left"
rm -f "$AS" "$GO"
