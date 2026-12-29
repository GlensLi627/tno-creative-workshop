# TNO创作工坊

**v0.3.0**　[策划](planning/README.md) · [文案](writing/README.md) · [美工](art/README.md) · [协作交接](HANDOFF.md) · [许可分区](LICENSING.md)

为《钢铁雄心 IV》The New Order 与子模组创作者整理的中文工作手册、模板和离线工具。可以独立查阅一章，也可以让三位合作者围绕同一份决定各自开工。非官方项目。

| 工坊 | 从这里开始 | 可直接取用 |
|---|---|---|
| **[策划](planning/README.md)** | 从提案、设定核对到阶段、机制、内容明细与实机验收 | [开发文件模板](planning/template.md) · [路线台账](planning/tracker.csv) |
| **[文案](writing/README.md)** | 从人物立场、文体、分支知情范围到审读与本地化 | [审美与反套路](references/aesthetics.md) · [十个改稿案例](references/revisions.md) · [工具](writing/tools.md) |
| **[美工](art/README.md)** | 从图槽、构图、换旗、材质和光源到头像、事件图与注册 | [委托单](art/brief.md) · [精修](art/flags.md) · [交付清单](art/manifest.csv) · [入库](art/delivery.md) |

## 美工生产工具与素材库

[从投影到交付](art/production.md) · [生产脚本](scripts/art) · [四组 CC0 材质](art/materials/README.md) · [文件摘要](art/materials/SHA256SUMS)

新增 Photoshop 分层构图、做旧、横旗投影、残色复核、像素徽记检查和 DDS 导出。基础手册仍可独立阅读。美工扩展使用 Node.js 22+、Python 及 Pillow，只有分层制作需要 Photoshop。

## 同一张调车单，三个人怎么做

> “要几节？”
>
> “就那两节。”抢修队长指了指站台。扛着粮袋的脚夫已经在车门口排起了队。

1. [策划决定车厢能给谁](planning/station.md)。玩家可以优先抢修，也可以照常运粮。两条路共用同一个开头。
2. [文案让两拨人出现在同一座站台](writing/README.md)。调车单压在时刻表上。哪个计划会落空，留给玩家决定。
3. [美工把镜头停在签字前](art/station.md)。如果画面里粮车已经驶离，第一项选择还成立吗？

把这三页并排读完，再用[路径数据](examples/paths.json)检查哪句话可以放在两条路线共用的位置。示例均为虚构练习。

## 五分钟试跑

在仓库根目录用 Python 3.11 或更高版本运行，无需第三方包或网络。Windows 可将 python 替换为 py -3。

~~~sh
python -B tests/smoke.py
python -B tests/workshop.py
python -B scripts/continuity.py examples/paths.json
python -B scripts/continuity.py examples/paths.json --path 甲
~~~

前两条分别输出六项和四项检查结果。后两条比较分支共有事实与甲线事实。用自己的图片时见 [PNG 清单工具](art/delivery.md)。这些检查不运行游戏，也不判断艺术质量。

## 给助手使用

保留整个目录及其相对路径，按 [SKILL.md](SKILL.md) 分工。为兼容旧版，技能调用名仍为 tno-writing，原有 scripts、references 和 examples 均留在原位。更新旧安装前先备份个人改动。

> 用 $tno-writing 读调车单练习。先交一页策划概要，再写共用正文与两个选项，最后给事件图构图方案。逐项检查是否泄露分支结果。只交审阅稿。

## 公开范围

程序代码采用 [MITNC-1.1](LICENSE) 源码可用许可（不属于 OSI 开源许可）。旧版 MIT 授权保留。原创文档与练习采用 CC BY 4.0，独立材质采用 CC0，详见[许可分区](LICENSING.md)。项目与游戏开发商及 TNO 制作组无官方隶属关系。仓库不附游戏文件、内部开发稿、照片库或工程母版。使用自有或获准使用的材料。

贡献请用虚构例子说明问题与改法，运行相关测试。请勿提交真实委托、私人路径、账号资料、未公开剧情、无权分发的素材或含这些信息的快照。
