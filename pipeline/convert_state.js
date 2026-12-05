// one time-of-day look: Cycles film JPGs + 8K pano JPG -> site WebPs
// usage: node convert_state.js <state> <framesDir> <pano.jpg> <siteDir>
const sharp=require("sharp"),fs=require("fs"),path=require("path");
const [state,frames,panoJpg,site]=process.argv.slice(2);
(async()=>{
  const d=path.join(site,"public/seq",state,"desktop"), m=path.join(site,"public/seq",state,"mobile");
  for(const x of [d,m,path.join(site,"public/pano")]) fs.mkdirSync(x,{recursive:true});
  const files=fs.readdirSync(frames).filter(f=>/^f\d{3}\.jpg$/.test(f)).sort();
  let bd=0,bm=0;
  for(const f of files){const b=f.replace(".jpg",".webp");
    await sharp(path.join(frames,f)).webp({quality:82,smartSubsample:true}).toFile(path.join(d,b));
    await sharp(path.join(frames,f)).resize(960,540).webp({quality:78}).toFile(path.join(m,b));
    bd+=fs.statSync(path.join(d,b)).size; bm+=fs.statSync(path.join(m,b)).size;}
  await sharp(panoJpg).webp({quality:86}).toFile(path.join(site,"public/pano",state+"_8k.webp"));
  await sharp(panoJpg).resize(4096,2048).webp({quality:84}).toFile(path.join(site,"public/pano",state+"_4k.webp"));
  console.log(state,files.length,"frames; film desktop",(bd/1e6).toFixed(1),"MB, mobile",(bm/1e6).toFixed(1),"MB");
})();
