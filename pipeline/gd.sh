#!/bin/bash
# Godot helper.  gd.sh import [proj]          import new assets (locked: one at a time)
#                gd.sh check  [proj]          parse every script, print errors
#                gd.sh run <secs> <scene> [proj] [-- user args]   off-screen real rendering run, hard timeout
S=./scratch; G=$S/tools/godot/Godot_v4.8-stable_win64.exe; HERE="$(cd "$(dirname "$0")/.." && pwd -W)"
cmd=$1; shift
# real watchdog: MSYS timeout cannot kill native programs. guard <secs> <cmd...>  (kills only the process it started)
guard(){ local t=$1; shift; nice -n 10 "$@" & local p=$!; ( n=0; while kill -0 $p 2>/dev/null; do sleep 0.5; n=$((n+1)); if [ $n -ge $((t*2)) ]; then w=$(cat /proc/$p/winpid 2>/dev/null); echo "TIMEOUT after ${t}s"; [ -n "$w" ] && taskkill //F //T //PID $w >/dev/null 2>&1; kill -9 $p 2>/dev/null; break; fi; done ) & local k=$!; wait $p; local r=$?; wait $k 2>/dev/null; return $r; }
filt(){ grep --line-buffered -vE "^\s*$|^Godot Engine|^Vulkan|^D3D12|OpenGL API|^\[ *[0-9]+% |^\[ DONE|Loading res|TextureStorage|GDScript backtrace|^\s+\[[2-9]\]|push_warning" ; }
case $cmd in
 import) P=${1:-$HERE/game}; L="$S/import.lock"; for i in $(seq 1 100); do mkdir "$L" 2>/dev/null && break; sleep 1; [ $i = 100 ] && { echo "import lock busy (another import is running); retry"; exit 9; }; done; trap 'rmdir "$L" 2>/dev/null' EXIT
   for f in "$P"/anim/*.glb; do [ -f "$f" ] && [ ! -f "$f.import" ] && printf '[remap]\n\nimporter="scene"\nimporter_version=1\ntype="PackedScene"\n\n[deps]\n\nsource_file="res://anim/%s"\n\n[params]\n\nanimation/fps=60.0\nanimation/remove_immutable_tracks=false\n_subresources={"nodes":{"PATH:AnimationPlayer":{"optimizer/enabled":false}}}\n' "$(basename "$f")" > "$f.import"; done
   $S/tools/py/Scripts/python.exe "$HERE/pipeline/fiximport.py" "$P"
   guard ${T:-105} $G --headless --path "$P" --import 2>&1 | filt | grep -E "ERROR|WARN|Error|error|at:" | head -${N:-40}; echo "import exit ${PIPESTATUS[0]}";;
 check) P=${1:-$HERE/game}; $S/tools/py/Scripts/python.exe "$HERE/pipeline/classes.py" "$P"; $S/tools/py/Scripts/python.exe "$HERE/pipeline/shader_lint.py" "$P" --fix | tail -5; guard 99 $G --headless --path "$P" -s res://tests/check.gd 2>&1 | filt | head -${N:-60}; guard 99 $G --headless --path "$P" -s res://tests/shaders.gd 2>&1 | filt | grep -vE "^ *[0-9]+ \| |^ *[0-9]+\|" | head -${N:-40};;
 run) T=$1; SC=$2; shift 2; P=$HERE/game; if [ -n "$1" ] && [ "$1" != "--" ]; then P=$1; shift; fi; [ "$1" = "--" ] && shift
   $S/tools/py/Scripts/python.exe "$HERE/pipeline/classes.py" "$P"
   guard $T $G --path "$P" --windowed --resolution ${RES:-960x540} --position -6000,100 --audio-driver Dummy --fixed-fps 60 --disable-vsync --quit-after ${Q:-4000} ${X} "$SC" -- --test "$@" 2>&1 | filt | head -${N:-80};;
esac
