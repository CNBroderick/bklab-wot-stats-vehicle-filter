const { chromium } = require("playwright");
const assert = require("node:assert/strict");
const [html, loader, source] = require("node:fs").readFileSync(0,"utf8").split("\0");

async function test() {
    const browser = await chromium.launch({channel:"chrome",headless:true});
    try {
        for (const mode of ["match","changed","missing","duplicate","failed","timeout","moduleError"]) {
            const page = await browser.newPage();
            await page.addInitScript(mode => {
                window.runs = [];
                const original = Node.prototype.appendChild;
                Node.prototype.appendChild = function(node) {
                    if (node.type === "module" && !node.src) {
                        window.patched = node.textContent;
                        // Preserve the startup guard, stub only the game engine entry point.
                        node.textContent = mode === "moduleError" ? 'import "./missing.js"' :
                            node.textContent.split("\n")[0] + 'import "../chunks/mock.js"; runs.push("patched")';
                    }
                    return original.call(this,node);
                };
                if (mode === "timeout") {
                    const schedule = window.setTimeout;
                    window.setTimeout = (fn, ms) => schedule(fn, ms === 5000 ? 1 : ms);
                }
            },mode);
            await page.route("**/*",async route=>{
                const req=route.request(), url=req.url();
                const send=body=>route.fulfill({contentType:"text/javascript",body});
                if(url.endsWith("/main.html"))return route.fulfill({contentType:"text/html",body:html});
                if(url.endsWith("bklab-vehicle-filter.js"))return send(loader);
                if(url.endsWith("mock.js"))return send("");
                if(url.endsWith("bundle.js")){
                    if(req.resourceType()==="script")return send('runs.push("original")');
                    if(mode==="failed")return route.abort();
                    if(mode==="timeout")await new Promise(resolve=>setTimeout(resolve,60));
                    if(mode==="missing")return send(source.replaceAll("onSaveFilter","unknown"));
                    if(mode==="duplicate")return send(source+source);
                    return send(mode==="changed"?source+" ":source);
                }
                return route.fulfill({status:404});
            });
            await page.goto("https://test.invalid/hangar/main/main.html");
            await page.waitForFunction(()=>runs.length>0,null,{timeout:3000});
            await page.waitForTimeout(120);
            assert.deepEqual(await page.evaluate(()=>runs),[["match","changed"].includes(mode)?"patched":"original"]);
            if(mode==="match")process.stdout.write(await page.evaluate(()=>window.patched));
            console.error(mode,"OK");
            await page.close();
        }
    } finally {await browser.close();}
}
test().catch(e=>{console.error(e);process.exitCode=1});


