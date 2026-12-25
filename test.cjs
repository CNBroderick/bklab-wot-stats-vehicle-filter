const [js,lib,roll,entry]=require('fs').readFileSync(0,'utf8').split('\0');
const {chromium}=require('playwright');
(async()=>{
 const browser=await chromium.launch({channel:'chrome'});
 try{
 const page=await browser.newPage();
 page.on('console',m=>console.error(m.text().slice(0,300)));
 const base='https://test.invalid/mono/';
 const files={'hangar/chunks/lib.js':lib,'hangar/chunks/rolldown-runtime.js':roll,'bklab_vehicle_filter/entry.js':entry};
 await page.route('**/*',r=>{
   const key=r.request().url().slice(base.length);
   return key===''?r.fulfill({contentType:'text/html',body:'<body></body>'}):
     files[key]?r.fulfill({contentType:'text/javascript',body:files[key]}):r.abort();
 });
 await page.goto(base);
 page.on('pageerror',e=>console.error(e.stack.slice(0,400)));
 const events=await page.evaluate(async code=>{
    const stub=new Proxy(()=>'',{get:(_,k)=>k==='then'?undefined:stub});
    window.systemLocale=stub; window.R=stub; window.engine=stub; window.viewEnv=stub;
    const lib=await import('./hangar/chunks/lib.js');
    lib.mt();
    const {React:Br,ReactDOM,jsxRuntime:ui}=window.module_externals;
    const si=(await import('./hangar/chunks/rolldown-runtime.js')).r(lib.hi());
    const old=si.jsx, oldMany=si.jsxs;
    const plugin=await lib.ht(location.href+'bklab_vehicle_filter/entry.js');
    const Empty=await plugin.init();
    const check=(cond,msg)=>{if(!cond)throw Error(msg)};
    check(Empty()===null && si.jsx!==old && si.jsxs!==oldMany,'module not active');
    let state,enabled=true;
    const settings={filters:{get:()=>state},change:event=>{state=change(state,event)}};
    const bindings={si,Br,Wr:null,wr:'specials',Wt:x=>x,$b:()=>settings,
       Yr:()=>({model:{bpState:{active:{get:()=>false}},rentVehiclesList:()=>[]}}),
       Dn:()=>({model:{isCrystalEarnEnabled:{get:()=>enabled},isDailyMultipliedXpEnabled:{get:()=>true},isFreeXpReserveEnabled:{get:()=>false}}}),
       Es:()=>'',zb:{},ia:x=>x,Lt:p=>p.path.split('.').pop(),pr:{},_r:{},ur:'unused',
       As:{resolve:()=>({readOrEmpty:()=>''})},Ne:lib.Or,d:{},rn:{},
       Ae:p=>si.jsx('button',{onClick:p.onClick,'aria-pressed':!!p.activated,children:p.children})};
    const {Panel,change,save}=Function(...Object.keys(bindings),code)(...Object.values(bindings));
    const root=ReactDOM.createRoot(document.body.appendChild(document.createElement('div')));
    async function render(){
        await new Promise((resolve,reject)=>{
            const timer=setTimeout(()=>reject(Error('Panel render timeout')),3000);
            root.render(si.jsx('div',{ref:el=>{if(el){clearTimeout(timer);resolve()}},children:si.jsx(Panel,{})}));
        });
        check(si.jsx===old,'toggle capture did not release jsx');
        return Array.from(document.querySelectorAll('button'));
    }
    const result=[];
    for(let mask=0;mask<8;mask++){
        state={levels:['level_8'],specials:['favorite'],bklabReady:[]};
        let buttons=await render();
        check(buttons.map(x=>x.textContent).join(',').endsWith('银+,经+,债+')&&!buttons.some(x=>x.textContent==='crystals'),document.body.innerText);
        const click=()=>buttons.slice(-3).forEach((b,i)=>{if(mask&(1<<i))b.click()});
        click();
        buttons=await render();
        buttons.slice(-3).forEach((b,i)=>check(b.ariaPressed===String(!!(mask&(1<<i))),'activation'));
        save({filters:settings.filters,searchName:{get:()=>'59'}},e=>result.push(e));
        click();
        check(!state.bklabBenefits && state.specials.join()==='favorite','clear');
    }
    enabled=false;
    check(!(await render()).some(b=>b.textContent==='债+'),'disabled bonds');
    enabled=true;
    await plugin.destroy();
    check(si.jsx===old&&si.jsxs===oldMany,'restore');
    check((await render()).some(b=>b.textContent==='crystals'),'native fallback');
    root.unmount();
    return result;
 },[
    js.slice(js.indexOf('function Mr('),js.indexOf('function Dr(')),
    js.slice(js.indexOf('function Gb('),js.indexOf('function Kb(')),
    'var '+js.slice(js.indexOf('fr=["bonus"'),js.indexOf(',vr=',js.indexOf('fr=["bonus"')))+';',
    'var '+js.slice(js.indexOf('Hb=Wt('),js.indexOf('function Wb(')),
    'var '+js.slice(js.indexOf('Xb=Wt('),js.indexOf('function Qb(')),
    'return {Panel:Xb,change:Lr,save:(t,s)=>{'+js.split('"onSaveFilter"')[1].split('()=>{')[1].split('})),{reset:')[0]+'}}'
 ].join('\n'));
 process.stdout.write(JSON.stringify(events));
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
