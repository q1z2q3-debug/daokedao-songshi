import asyncio, os, json
from playwright.async_api import async_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

CHECK = """() => {
  const H = [];
  [...document.querySelectorAll('*')].forEach(e=>{
    const c=getComputedStyle(e);
    if(e.scrollWidth > e.clientWidth+2 && !['auto','scroll'].includes(c.overflowX)) H.push(e.tagName+'.'+e.className);
  });
  // 文本块重叠
  const sel='p,h1,h2,li,td,th,.zz,.zibox,.audlab,.audwrap,.byline,.tag,.kk,.pp,.steps,.zirow,.hero';
  const boxes=[];
  document.querySelectorAll(sel).forEach(e=>{
    const r=e.getBoundingClientRect();
    if(r.width>2 && r.height>2 && getComputedStyle(e).visibility!=='hidden') boxes.push([e,r]);
  });
  const OV=[];
  for(let i=0;i<boxes.length;i++)for(let j=i+1;j<boxes.length;j++){
    const [a,ra]=boxes[i],[b,rb]=boxes[j];
    if(a.contains(b)||b.contains(a)) continue;
    const ox=Math.min(ra.right,rb.right)-Math.max(ra.left,rb.left);
    const oy=Math.min(ra.bottom,rb.bottom)-Math.max(ra.top,rb.top);
    if(ox>4&&oy>4) OV.push(a.tagName+'|'+b.tagName+' @'+Math.round(ra.top));
  }
  const img=document.querySelector('.hero img');
  return {H:H.slice(0,6), OV:OV.slice(0,6), img: img? [img.naturalWidth, img.complete]:null,
          auds: document.querySelectorAll('audio').length,
          audsrc: (()=>{const a=document.querySelector('audio');return a?a.src.slice(0,30):''})()};
}"""

async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path="/usr/local/bin/chromium")
        pg = await b.new_page(viewport={"width":390,"height":844}, device_scale_factor=2,
                              is_mobile=True, has_touch=True)
        bad=[]
        for n in range(1,65):
            f=f"file://{ROOT}/docs/lesson{n:03d}.html"
            await pg.goto(f); await pg.wait_for_timeout(120)
            for v in ["kid","parent","both"]:
                await pg.evaluate(f"document.body.className='v-{v}'")
                r = await pg.evaluate(CHECK)
                if r["H"] or r["OV"]:
                    bad.append((n,v,r))
            await pg.evaluate("document.body.className='v-kid'")
        print("页数 64，问题页", len(bad))
        for n,v,r in bad[:10]:
            print(n,v,r)
        await b.close()
asyncio.run(main())
