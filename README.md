# 履迹 · 坦克收益筛选 0.0.1

插件 ID 为 bklab.wot.vehicle.filter，基于 360 国服 PC 2.4.2.2 #1019 验证。退出游戏，移走 mods/2.4.2.2/ 中旧版 bklab.wot.vehicle.filter_*.wotmod 和 bklab.wot.credits_*.wotmod，再放入 dist/bklab.wot.vehicle.filter_0.0.1.wotmod。不能与旧版同装。卸载时退出游戏并移走新版文件。

在“我的坦克 → 特殊分类”使用下列按钮。再次点击取消，多选时必须同时满足各项条件。可叠加等级、类型、收藏等条件，原生重置会清除选择。

| 按钮 | 判定 | 保存 |
| --- | --- | --- |
| 银+ | 自带银币加成，满足经+且非特殊奖励车 | 当前界面 |
| 经+ | 车辆详情的经验权益，isPremium 且非仅限前线模式。与每日首胜倍率独立 | 当前界面 |
| 债+ | 可赚取战争债券，复用原生 crystals 筛选和 crystalEarning 字段，不判断剩余周额度或额外倍率 | 沿用游戏设置 |

原生债券图标移到收益按钮组并显示为“债+”。游戏关闭该筛选时同步隐藏。无需战绩助手，不访问外部网络，不产生云端费用。

[官网下载与实测截图](https://wot.ly.run/vehicle-filter)。也可以使用偶游盒子打开 dist 下与游戏版本匹配的 WBP 增强包，两种方式任选一种。构建从 meta.xml 读取插件版本，从游戏 version.xml 读取客户端版本，同时输出 WOTMOD、WBP 和带 SHA-256 的 latest.json。每次更新保留同一 WBP ID。

## 运行方式及限制

- Python 扩展 VehiclesInfoPresenter 返回的车辆数据。在本版客户端脚本中未找到车库 Gameface 通用 JS 执行接口。WebBrowser 的 executeJavascript 属于另一套浏览器接口。
- 包内仅覆盖车库 main/main.html 的加载入口，引入独立 bklab-vehicle-filter.js。它异步读取同目录原生 bundle.js，通过 specials、crystalEarning、onSaveFilter、提示组件和特殊分类列表识别代码，动态获取函数参数和组件变量。各处均须唯一匹配且按钮绑定一致，才会在内存中修改脚本，添加按钮、判断条件并排除账号保存字段，随后以模块方式启动。不会写回游戏文件。每次创建该页面都会多一次本地文本读取与处理。
- 读取失败、内容不匹配、模块加载报错或 5 秒未启动时尝试启动原版。注入模块开始执行后不再回退，避免双重初始化。加载器本身未启动或引擎不支持动态模块时无法保证回退。
- 覆盖同一 HTML 的插件仍可能冲突。客户端小更新后可将同一包放入新版本 mods 目录试用。无关脚本变化和压缩变量改名通常无需重新打包。入口 HTML、依赖路径、业务字段或控制流变更时可能仍需适配。车库异常时退出游戏并移走该包。
- Python 接口缺失时记录警告并保留原生车辆数据。缺少银币或经验字段的车辆不会被相应条件排除，此时结果可能不准确。

## 验证

在本目录用 Python 2.7 依次执行 build.py 和 test.py，唯一参数为游戏根目录。测试还需 Node.js、Chrome 和通过 npm install 安装的 Playwright、Acorn 和 esbuild 依赖。构建自动查找 gui*.pkg 中的车库入口，不限定包号或文件哈希。

测试用 Chrome 拦截本地模拟请求，读取真实脚本文本并截取注入结果，以桩模块代替引擎启动。Node 分别在原版和 esbuild 重新压缩的脚本上验证按钮、64 种条件组合、取消和保存。另测变量替换、缺失及重复特征、超时和模块加载失败。模拟车辆对象验证包中 Python 字节码。未覆盖真实 Gameface 资源协议、动态模块执行和界面渲染。

实机验收时请检查车库可加载、三项按钮及提示、与详情页权益的一致性、等级组合、取消和重置。加载器控制台前缀为 [vehicle-filter]。


偶游盒子按正方形显示封面。更新 preview/game.png 后运行 node preview/render.cjs 生成 700 × 700 的 wbpimg.jpg，再运行打包脚本。
