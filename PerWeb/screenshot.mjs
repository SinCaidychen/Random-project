import { chromium } from 'playwright';
import { fileURLToPath } from 'url';
import path from 'path';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const file = 'file://' + path.join(__dirname, 'index.html').replace(/\\/g, '/');
const label = process.argv[2] || 'current';

const browser = await chromium.launch();
const page = await browser.newPage();

// Desktop
await page.setViewportSize({ width: 1280, height: 900 });
await page.goto(file, { waitUntil: 'networkidle' });
await page.waitForTimeout(600);
await page.screenshot({ path: `screenshot_${label}_desktop.png`, fullPage: true });

// Mobile
await page.setViewportSize({ width: 375, height: 812 });
await page.goto(file, { waitUntil: 'networkidle' });
await page.waitForTimeout(400);
await page.screenshot({ path: `screenshot_${label}_mobile.png`, fullPage: true });

await browser.close();
console.log(`Done: screenshot_${label}_desktop.png + _mobile.png`);
