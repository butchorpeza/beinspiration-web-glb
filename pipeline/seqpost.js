// Cycles JPG frames -> WebP for the site (desktop 1600x900, mobile 960x540)
const sharp=require("sharp"),fs=require("fs"),path=require("path");
const [src,site]=process.argv.slice(2);
(async()=>{
  const out={d:path.join(site,"public/seq/desktop"),m:path.join(site,"public/seq/mobile")};
  for(const d of Object.values(out)) fs.mkdirSync(d,{recursive:true});
  const files=fs.readdirSync(src).filter(f=>/^f\d{3}\.jpg$/.test(f)).sort();
  let bd=0,bm=0;
  for(const f of files){
    const base=f.replace(".jpg",".webp");
    await sharp(path.join(src,f)).webp({quality:82,smartSubsample:true}).toFile(path.join(out.d,base));
    await sharp(path.join(src,f)).resize(960,540).webp({quality:78}).toFile(path.join(out.m,base));
    bd+=fs.statSync(path.join(out.d,base)).size; bm+=fs.statSync(path.join(out.m,base)).size;
  }
  console.log(files.length,"frames; desktop %s MB, mobile %s MB",(bd/1e6).toFixed(1),(bm/1e6).toFixed(1));
})();
