const { chromium } = require('playwright')
const path = require('node:path')
const { pathToFileURL } = require('node:url')
;(async () => {
  const browser = await chromium.launch({channel:'chrome'})
  try {
    const page = await browser.newPage({viewport:{width:350,height:350},deviceScaleFactor:2})
    await page.goto(pathToFileURL(path.join(__dirname,'index.html')).href)
    const ok = await page.locator('img').evaluate(img =>
      img.naturalWidth > 0 && Math.abs(img.width / img.height - img.naturalWidth / img.naturalHeight) < 0.003)
    if (!ok) throw Error('Invalid screenshot aspect ratio')
    await page.screenshot({path:path.join(__dirname,'../wbpimg.jpg'),quality:94})
  } finally { await browser.close() }
})()
