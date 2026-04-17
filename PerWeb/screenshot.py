import asyncio, sys, pathlib
from playwright.async_api import async_playwright

async def main():
    label = sys.argv[1] if len(sys.argv) > 1 else 'current'
    base = pathlib.Path(__file__).parent
    url = 'file:///' + str(base / 'index.html').replace('\\', '/')

    async with async_playwright() as p:
        browser = await p.chromium.launch()
        page = await browser.new_page()

        # Desktop
        await page.set_viewport_size({'width': 1280, 'height': 900})
        await page.goto(url, wait_until='networkidle')
        # Force all reveal elements visible for screenshot
        await page.add_style_tag(content='.reveal { opacity: 1 !important; transform: none !important; transition: none !important; }')
        await page.wait_for_timeout(400)
        await page.screenshot(path=str(base / f'screenshot_{label}_desktop.png'), full_page=True)

        # Mobile
        await page.set_viewport_size({'width': 375, 'height': 812})
        await page.goto(url, wait_until='networkidle')
        await page.add_style_tag(content='.reveal { opacity: 1 !important; transform: none !important; transition: none !important; }')
        await page.wait_for_timeout(300)
        await page.screenshot(path=str(base / f'screenshot_{label}_mobile.png'), full_page=True)

        await browser.close()
        print(f'Done: screenshot_{label}_desktop.png + _mobile.png')

asyncio.run(main())
