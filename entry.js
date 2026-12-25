import * as lib from "../hangar/chunks/lib.js";

const benefits = [
    ["银+", "银币加成", "仅显示有银币加成的坦克", "credits"],
    ["经+", "经验加成", "仅显示自带经验加成的坦克，不含每日首胜倍率", "xp"],
    ["债+", "战争债券加成", "仅显示可赚取战争债券的坦克", "crystals"]
];

function attach() {
    const ui = window.module_externals?.jsxRuntime;
    const tooltip = Object.values(lib).find(fn => typeof fn === "function" && fn.name === "useSimpleTooltip");
    if (!tooltip || !ui?.jsx || !ui.jsxs) throw Error("Unsupported hangar UI");
    const {jsx, jsxs} = ui;
    let Toggle, active = true, reported = false;

    function Benefit({item: [label, header, body, value]}) {
        return jsx(Toggle, {
            tooltip: tooltip({header, body}),
            event: {field: value === "crystals" ? "specials" : "bklabBenefits", type: "regular", value},
            children: jsx("div", {style: {color:"#e4e7ea", fontSize:"15rem", fontWeight:"bold"}, children:label})
        });
    }
    // React renders the stock buttons before this sibling. Keep the original
    // crystal control if the client no longer exposes a compatible toggle.
    function Tail({bond}) {
        if (!active || !Toggle) return bond || null;
        if (!reported) {
            reported = true;
            console.info("[bklab.filter.native] special buttons ready");
        }
        return benefits.slice(0, bond ? 3 : 2).map(item => jsx(Benefit, {item}, item[3]));
    }
    function single(type, props, key) {
        if (active && !Toggle && props?.event?.field === "specials" &&
            props.event.type === "regular" && props.event.value === "favorite" &&
            typeof props.tooltip?.onClick === "function") {
            Toggle = type;
            if (ui.jsx === single) ui.jsx = jsx;
        }
        return jsx(type, props, key);
    }
    function many(type, props, key) {
        if (!active || type !== "div" || !Array.isArray(props?.children)) return jsxs(type, props, key);
        const children = props.children;
        const row = children[0];
        if (Array.isArray(row) &&
            row.length && row.every(el => typeof el?.props?.special === "string" && el.props.imagePath)) {
            const ids = row.map(el => el.props.special);
            if (ids.includes("favorite") && ids.includes("premium") && ids.includes("elite")) {
                const bond = row[ids.indexOf("crystals")];
                const next = [row.filter(el => el !== bond), ...children.slice(1),
                    jsx(Tail, {bond}, "bklab-benefits")];
                return jsxs(type, {...props, children: next}, key);
            }
        }
        return jsxs(type, props, key);
    }
    function detach() {
        active = false;
        if (ui.jsx === single) ui.jsx = jsx;
        if (ui.jsxs === many) ui.jsxs = jsxs;
    }
    try {
        ui.jsx = single;
        ui.jsxs = many;
    } catch (error) {
        detach();
        throw error;
    }
    return detach;
}

export default {
    async plugin() {
        let detach;
        return {
            async init() {
                try { detach ??= attach(); }
                catch (error) { console.warn("[bklab.filter.native]", error); }
                return function Empty() { return null; };
            },
            async destroy() { detach?.(); detach = undefined; }
        };
    }
};
