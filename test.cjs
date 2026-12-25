const assert = require("node:assert/strict");
const acorn = require("acorn");
const js = require("node:fs").readFileSync(0, "utf8");
const options={ecmaVersion:"latest",sourceType:"module"};
const program=acorn.parse(js,options);
const text=node=>js.slice(node.start,node.end);
const find=(nodes,marker)=>nodes.find(node=>text(node).includes(marker));
const functions=program.body.filter(n=>n.type==="FunctionDeclaration");
const special=find(functions,".crystalEarning;");
const predicate=find(functions,".bklabBenefits?.some");

const toggle=functions.find(n=>text(n).includes('return"regular"===')&&text(n).includes('.field,'));
const update=functions[functions.indexOf(toggle)-1];
const declarations=program.body.filter(n=>n.type==="VariableDeclaration").flatMap(n=>n.declarations);
const panel=find(declarations,".specialIds??");
const p=text(predicate), row=text(panel);
const get=(str,pattern)=>{assert(str.match(pattern),String(pattern)+" "+str.slice(0,100));return str.match(pattern)[1]};
const [tip,jsx,button]=get(js,/function bklabBindings\(\)\{return \[([^\]]+)/).split(",");
const bindings={
    [get(p,/&&([\w$]+)\([\w$]+\)&&![\w$]+\?\.fromWotPlus/)]:()=>false,
    [get(p,/Object\.keys\(([\w$]+)\)\)if\([\w$]+ in [\w$]+&&\(/)]:{},
    [get(p,/ in ([\w$]+)&&!/)]:{levels:(e,t)=>!e.levels||e.levels.includes("level_"+t.level)},
    [get(p,/([\w$]+)\([\w$]+\.role\)/)]:()=>null,
    [tip]:x=>x,[button]:{},
    [get(row,/^\w+=([\w$]+)\(function/)]:x=>x,
    [get(row,/className:([\w$]+)\(/)]:()=>"",
    [get(row,/([\w$]+)\.toggleContainer/)]:{},
    [get(row,/\.jsx\)\(([\w$]+),\{imagePath/)]:{},
    [get(row,/\.specialIds\?\?([\w$]+)/)]:["favorite","crystals","bonus"],
    [get(row,/const [\w$]+=([\w$]+)\(\)/)]:()=>settings,
    [get(row,/([\w$]+)\(\),[\w$]+=[\w$]+\.model\.bpState/)]:()=>({model:{bpState:{active:{get:()=>false}},rentVehiclesList:()=>[]}}),
    [get(row,/([\w$]+)\(\)\?\.model/)]:()=>({model:{isCrystalEarnEnabled:{get:()=>enabled},isDailyMultipliedXpEnabled:{get:()=>true},isFreeXpReserveEnabled:{get:()=>false}}})
};
let settings,enabled;
const {Pr,Lr,renderPanel}=Function(...Object.keys(bindings),`
const ${jsx}={jsx:(tag,props)=>tag===BklabBenefitButton?tag(props):props,jsxs:(tag,p)=>p.children.flat().filter(Boolean)};
${[special,predicate,update,toggle].map(text).join("\n")}
var ${row};
${js.slice(js.indexOf("function bklabBindings("))}
return {Pr:${predicate.id.name},Lr:${toggle.id.name},renderPanel:${panel.id.name}}`)(...Object.values(bindings));
function render(flag,custom){enabled=flag;settings={specialIds:custom};return renderPanel({});}
const saveBody=js.split('"onSaveFilter"')[1].split('()=>{')[1].split('})),{reset:')[0];
const save=Function(get(saveBody,/([\w$]+)\.filters\.get/),get(saveBody,/([\w$]+)\(\{filters:JSON/),saveBody);
const controls=render(true);
assert.deepEqual(controls.map(b=>b.special||b.children.children),["favorite","bonus","银+","经+","债+"]);
assert.equal(render(false).length,4);
assert.deepEqual(render(true,["crystals"]).map(b=>b.special),["crystals"]);
const buttons=controls.slice(-3);
assert.deepEqual(buttons.map(b=>b.tooltip.header),["银币加成","经验加成","战争债券加成"]);
const initial={levels:["level_8"],specials:["favorite"]};

for(let mask=0;mask<8;mask++){
    const toggle=f=>buttons.reduce((v,b,i)=>mask&(1<<i)?Lr(v,b.event):v,f);
    const filters=toggle(initial);
    for(let bits=0;bits<8;bits++){
        const tank={bklabCredits:!!(bits&1),bklabExperience:!!(bits&2),crystalEarning:!!(bits&4),level:8,favorite:true};
        assert.equal(Pr(filters,tank),(bits&mask)===mask);
        assert(!Pr(filters,{...tank,level:9}));
        assert(!Pr(filters,{...tank,favorite:false}));
    }
    assert.deepEqual(toggle(filters),initial);
    save({filters:{get:()=>filters},searchName:{get:()=>"59"}},payload=>{
        assert.deepEqual(JSON.parse(payload.filters),{...initial,specials:mask&4?["favorite","crystals"]:["favorite"],text_search:["59"]});
    });
}


