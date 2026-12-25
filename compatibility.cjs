const vm = require("node:vm");
const assert = require("node:assert/strict");
const esbuild = require("esbuild");
const [loader,source] = require("node:fs").readFileSync(0,"utf8").split("\0");
const patch = vm.runInNewContext(loader.split("// Only one module")[0]+"return patch; })()");
const baseline = patch(source);

// 按作用域改名，包含 $ 标识符。还原后新增的表达式也必须与基线逐字一致。
const areas = [
    ["function Pr(", "function Er(", ["Pr","e","t","a"]],
    ["const s=a.createCallback(e=>e,\"onSaveFilter\"", "})),{reset:", ["s","e","a","t"]],
    ["var Xb=", "function Qb(", ["Xb","t","d","e","n"]]
];
function rename(str,names) {
    return str.replace(new RegExp("\\b("+names.join("|")+")\\b","g"),v=>"$updated_"+v);
}
let variant=source;
for(const [start,end,names] of areas){
    const i=variant.indexOf(start), j=variant.indexOf(end,i+1);
    assert(i>=0&&j>i);
    variant=variant.slice(0,i)+rename(variant.slice(i,j),names)+variant.slice(j);
}
variant=rename(variant,["si","qb","Ne","Gb"]);
assert(patch(variant).replaceAll("$updated_","")===baseline,"renamed bindings");
const remangled=esbuild.transformSync(source,{minifyIdentifiers:true,minifyWhitespace:true}).code;
assert(!remangled.includes("function Pr(e,t,a){"));
const result=patch(remangled);
esbuild.transformSync(result,{loader:"js"});
require("node:child_process").execFileSync(process.execPath,["test.cjs"],{input:result});
for(const [key,label] of [
    [".specials??","vehicle predicate"],[".crystalEarning","bond eligibility"],
    ['"onSaveFilter"',"save filter"],[".tooltipHeaderMap","toggle tooltip"],
    [".specialIds??","special section"],["imagePath:t.imagesMap","special buttons"]
]){
    assert.throws(()=>patch(source.replaceAll(key,"missing")),new RegExp(label));
}
assert.throws(()=>patch(baseline),/already patched/);
assert.throws(()=>patch(source+source),/ambiguous/);
console.error("binding equivalence, esbuild, missing and duplicate anchors OK");

