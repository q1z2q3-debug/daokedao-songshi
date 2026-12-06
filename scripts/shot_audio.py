import asyncio, sys, os
from playwright.async_api import async_playwright
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
async def main():
    codes = sys.argv[1:] or ["001"]
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path="/usr/local/bin/chromium")
        pg = await b.new_page(viewport={"width":390,"height":844}, device_scale_factor=2)
        for c in codes:
            await pg.goto(f"file://{ROOT}/docs/lesson{c}.html")
            await pg.wait_for_timeout(400)
            el = await pg.query_selector(".kid")
            await el.screenshot(path=f"/tmp/ss/aud{c}.png")
            over = await pg.evaluate("""() => [...document.querySelectorAll('*')].filter(e=>e.scrollWidth>e.clientWidth+2 && !['auto','scroll'].includes(getComputedStyle(e).overflowX)).length""")
            print(c, "overflow", over)
        await b.close()
asyncio.run(main())
