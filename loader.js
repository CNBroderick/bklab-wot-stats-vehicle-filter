(() => {
// 只接受唯一匹配。所有坐标均基于原始文本，校验通过后一次性应用。
function unique(text, pattern, name) {
    const match = pattern.exec(text);
    if (!match || pattern.exec(text)) throw Error(name + (match ? ": ambiguous" : ": missing"));
    return match;
}

function patch(source) {
    if (source.includes("bklabBenefits")) throw Error("already patched");
    const predicate = unique(source,
        /function\s+[\w$]+\(\s*([\w$]+)\s*,\s*([\w$]+)\s*,\s*[\w$]+\s*\)\s*\{(?=[^{}]{0,120}[\w$]+\s*=\s*\1\.specials\s*\?\?\s*\[\s*\][^}]{0,140}["']rented["'])/g,
        "vehicle predicate");
    unique(source, /case\s*["']crystals["']\s*:\s*return\s+[\w$]+\.crystalEarning\b/g, "bond eligibility");

    // 仅在序列化副本上去掉本地选项，保留原生筛选与搜索。
    const save = unique(source,
        /["']onSaveFilter["'][^]{0,180}?\.filters\.get\(\)[^]{0,100}?\.searchName\.get\(\)[^]{0,80}?filters\s*:\s*JSON\.stringify\(\s*\{\s*\.\.\.\s*([\w$]+)(?=\s*,\s*text_search\s*:)/g,
        "save filter");

    // 提取提示 hook、JSX 运行时和原生开关组件，避免依赖压缩后的变量名。
    const tip = unique(source,
        /\.tooltipHeaderMap\b[^]{0,350}?tank_carousel_filter\.tooltip\.[^]{0,160}?=\s*([\w$]+)\(\{header\s*:[^]{0,140}?body\s*:\s*[\w$]+\}\);\s*return\s*\(0,\s*([\w$]+)\.jsx\)\(\s*([\w$]+),\s*\{\.\.\.[\w$]+,\s*tooltip\s*:/g,
        "toggle tooltip");
    const panel = unique(source,
        /([\w$]+)\.specialIds\s*\?\?[^]{0,350}?\.isCrystalEarnEnabled\.get\(\)[^]{0,400}?["']crystals["'][^]{0,240}?\.toggleContainer\b[^]{0,120}?children\s*:\s*\[\s*([\w$]+)(?=\.map\()/g,
        "special section");
    const start = panel.index + panel[0].length;
    const row = unique(source.slice(start,start+450),
        /^\.map\([^]{0,80}?\(0,\s*([\w$]+)\.jsx\)\([^]{0,80}?imagePath\s*:\s*([\w$]+)\.imagesMap[^]{0,80}?special\s*:\s*[\w$]+\s*\}[^]{0,140}?,(?=\s*[\w$]+\.children\s*\])/g,
        "special buttons");
    if (row[1] !== tip[2] || row[2] !== panel[1]) throw Error("inconsistent button bindings");

    const [_, options, ids] = panel;
    const insert = predicate.index + predicate[0].length;
    const end = save.index + save[0].length;
    const changes = [
        [insert, insert, `if(${predicate[1]}.bklabBenefits?.some(bklabKey=>${predicate[2]}[bklabKey]===false))return false;`],
        [end-save[1].length, end, `(({bklabBenefits,...rest})=>rest)(${save[1]})`],
        [start, start, `.filter(bklabId=>${options}.specialIds||bklabId!=="crystals")`],
        [start+row[0].length, start+row[0].length, `!${options}.specialIds&&bklabBenefits(${ids}.includes("crystals")),`]
    ];
    for (const [from,to,code] of changes.sort((a,b)=>b[0]-a[0]))
        source = source.slice(0,from) + code + source.slice(to);
    // 在模块作用域读取原生组件，避免与内部同名局部变量冲突。
    return source + `
function bklabBindings(){return [${tip[1]},${tip[2]},${tip[3]}]}
function BklabBenefitButton({label,header,body,field="bklabBenefits",value}){
    const [tooltip,ui,toggle]=bklabBindings();
    const tip=tooltip({header,body});
    return (0,ui.jsx)(toggle,{
        tooltip:tip,event:{field,type:"regular",value},
        children:(0,ui.jsx)("div",{style:{color:"#e4e7ea",fontSize:"15rem",fontWeight:"bold"},children:label})
    });
}
function bklabBenefits(showBonds){
    const [,ui]=bklabBindings();
    return [
        {label:"银+",header:"银币加成",body:"仅显示有银币加成的坦克",value:"bklabCredits"},
        {label:"经+",header:"经验加成",body:"仅显示自带经验加成的坦克，不含每日首胜倍率",value:"bklabExperience"},
        ...(showBonds?[{label:"债+",header:"战争债券加成",body:"仅显示可赚取战争债券的坦克",field:"specials",value:"crystals"}]:[])
    ].map(props=>(0,ui.jsx)(BklabBenefitButton,props,props.value));
}
`;
}

// Only one module may start, even if the resource request finishes late.
const url = "../main/bundle.js";
const state = window.bklabVehicleFilterLoader = {phase:"reading"};
const timer = setTimeout(() => original("timeout"), 5000);
function original(reason) {
    if (state.phase === "started" || state.phase === "original") return;
    state.phase = "original";
    clearTimeout(timer);
    console.warn("[vehicle-filter] original hangar", reason);
    const script = document.createElement("script");
    script.type = "module";
    script.src = url;
    document.head.appendChild(script);
}
state.start = () => {
    if (state.phase !== "loading") throw Error("hangar already loaded");
    state.phase = "started";
    clearTimeout(timer);
    console.info("[vehicle-filter] patched hangar");
};
try {
    const req = new XMLHttpRequest();
    req.open("GET", url, true);
    req.onerror = req.onabort = () => original("read error");
    req.onload = () => {
        if (state.phase !== "reading") return;
        try {
            const body = patch(req.responseText);
            const script = document.createElement("script");
            script.type = "module";
            script.onerror = () => original("module error");
            script.textContent = "window.bklabVehicleFilterLoader.start();\n" + body;
            state.phase = "loading";
            document.head.appendChild(script);
        } catch (err) { original(err); }
    };
    req.send();
} catch (err) { original(err); }

})();



