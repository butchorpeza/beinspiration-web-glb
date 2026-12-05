#!/bin/zsh
# post-bake: encode lightmaps, compress GLB, copy assets into the site
set -e
N=$1; BAKE=$2; SITE=$3
B=/Applications/Blender.app/Contents/MacOS/Blender
GT=$N/tools/node_modules/.bin/gltf-transform
$B -b --factory-startup --python $N/scripts/encode_lm.py -- $BAKE $BAKE/enc 2>&1 | grep -E "^ENC|Traceback"
cd $N/tools && node -e '
const sharp=require("sharp"),fs=require("fs"),path=require("path");
const [enc,site]=process.argv.slice(1);
const scales=JSON.parse(fs.readFileSync(path.join(enc,"scales.json")));
(async()=>{const maps=[];
for(const s of scales){const src=path.join(enc,s.name+".png");
 await sharp(src).webp({quality:90,smartSubsample:true}).toFile(path.join(site,"public/lightmaps",s.name+".webp"));
 await sharp(src).resize(1024,1024).webp({quality:88}).toFile(path.join(site,"public/lightmaps",s.name+"_1k.webp"));
 maps.push({url:"/lightmaps/"+s.name+".webp",urlLow:"/lightmaps/"+s.name+"_1k.webp",scale:s.scale});}
const cfg={maps,intensity:1.0,envIntensity:1.0,envMap:"/env/room_probe.hdr",exposure:1.0};
fs.writeFileSync(path.join(site,"src/lightmaps.json"),JSON.stringify(cfg,null,2));console.log(JSON.stringify(cfg));})();
' $BAKE/enc $SITE
for spec in "room.glb 2048" "room_mobile.glb 1024"; do
  set -- ${=spec}
  $GT optimize $BAKE/room.glb $SITE/public/models/$1 --compress meshopt --texture-compress webp --texture-size $2 \
    --simplify false --join false --instance false --flatten false 2>&1 | grep info
done
cp ${PROBE:-$N/probe/room_probe.hdr} $SITE/public/env/room_probe.hdr
ls -la $SITE/public/models $SITE/public/lightmaps $SITE/public/env
