#!/bin/zsh
# golden -> dusk -> midnight: film (120 frames, resumable) then 8K panorama for each
N=$1; R=${2:-$1}; B=/Applications/Blender.app/Contents/MacOS/Blender
for p in golden dusk midnight; do
  echo "== $p film $(date +%H:%M)"
  PRESET=$p WINDOW=forest PYTHONUNBUFFERED=1 $B -b --disable-autoexec "$N/src/Beinspiration_103.blend" --python-exit-code 1 \
    --python $N/scripts/sequence.py -- "$N/src/Textures" "$N/mapjson.txt" "$R/seq_$p" 120 1600 900 128 > $R/seq_$p.log 2>&1
  echo "   film exit $? frames $(ls $R/seq_$p 2>/dev/null | wc -l)"
  echo "== $p pano $(date +%H:%M)"
  PRESET=$p WINDOW=forest $B -b --disable-autoexec "$N/src/Beinspiration_103.blend" --python-exit-code 1 \
    --python $N/scripts/pano.py -- "$N/src/Textures" "$N/mapjson.txt" "$R/pano_$p.jpg" 8192 128 > $R/pano_$p.log 2>&1
  echo "   pano exit $?"
done
echo "== ALL DONE $(date +%H:%M)"
