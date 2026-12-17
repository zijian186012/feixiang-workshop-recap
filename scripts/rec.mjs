const fs=await import("node:fs/promises");
export async function record(page, outDir, durMs, actions){
  await fs.rm(outDir,{recursive:true,force:true}); await fs.mkdir(outDir,{recursive:true});
  const t0=Date.now(); let n=0; const meta=[]; let done=false;
  const grab=(async()=>{ while(!done){ const ts=Date.now(); const r=await page.cdp("Page.captureScreenshot",{format:"jpeg",quality:75,optimizeForSpeed:true}); const f=`${outDir}/f${String(n).padStart(5,"0")}.jpg`; await fs.writeFile(f,Buffer.from(r.data,"base64")); meta.push([f,(ts-t0)/1000]); n++; } })();
  await actions(t0);
  while(Date.now()-t0<durMs) await new Promise(r=>setTimeout(r,50));
  done=true; await grab;
  let txt=""; for(let i=0;i<meta.length;i++){ const d=i<meta.length-1? meta[i+1][1]-meta[i][1] : 0.05; txt+=`file '${meta[i][0]}'\nduration ${d.toFixed(4)}\n`; }
  txt+=`file '${meta[meta.length-1][0]}'\n`; await fs.writeFile(outDir+"/list.txt",txt); return [meta.length, meta.length/((Date.now()-t0)/1000)];
}
