# 履迹 · 坦克收益筛选

[下载与安装](https://wot.ly.run/vehicle-filter) · [更新日志](https://wot.ly.run/vehicle-filter-changelog) · [架构变更](CHANGELOG.md)

360 国服 PC 端 2.4.2.2。在普通车库「坦克筛选 → 特殊分类」点击银+、经+、债+，多选取交集。银币排除特殊奖励车，经验保留符合条件的奖励车，均排除前线专用车。债券筛选看赚取资格，不检查本周额度。

退出游戏，移走旧版和实验版筛选插件。将 WOTMOD 放入游戏目录的 `mods/2.4.2.2/`，或用偶游盒子打开 WBP，二选一。无需战绩助手和 OpenWG。

## 构建和验证

准备 Python 2.7、Node.js 和 Chrome。在仓库根目录执行 `npm install`，再用 Python 2.7 运行 `python build.py "游戏根目录"`。产物位于 dist，包括 ZIP_STORED 格式的 WOTMOD、WBP 和 latest.json。

构建从本机游戏包读取资源，在 Chrome 模拟引擎接口，验证独立模块加载、按钮切换和卸载。Python 测试使用客户端筛选方法和模拟库存。测试脚本引用 2.4.2.2 压缩符号，客户端更新后可能需要单独调整。正式包不含游戏脚本。排查时可在 game.log 搜索 bklab.filter.native。
