# 制作工具 · 从投影试样到交付

[美工工坊](README.md) · [材质库](materials/README.md) · [生产脚本](../scripts/art) · [许可分区](../LICENSING.md)

公开版抽取自美工工作流 3.4。用自有素材替换工程输入。以下命令从仓库根目录执行，路径仅为示例。准备 Python 3.11+、Pillow 和 Node.js 22+。Photoshop 只用于分层制作。只读入可信文件，输出目录使用新名字。试跑不改游戏目录。

~~~sh
python -m pip install Pillow
python -B tests/production.py
node tests/fringe.cjs
~~~

## 1　先做一张没有项目依赖的试样

把自己的横稿导出为 8 位 RGB 或 RGBA 非交错 PNG。没有横稿时，可借材质预览单测几何。下列命令生成 144×96 的透明试样，仅供检查投影。

~~~sh
node scripts/art/project.cjs art/materials/Metal010.png proof.png 26 left
node scripts/art/project.cjs art/materials/Metal010.png proof-right.png 26 right
~~~

[drape.js](../scripts/art/drape.js) 按折线和曲面反求坐标。[project.cjs](../scripts/art/project.cjs) 提供 9、26、39 三组几何，left / right 两个方向。右侧按镜像处理，含文字的专稿应另行校对。投影试样未带人物、杆、烟雾与遮挡。只需要平铺纹理时直接使用颜色贴图。

## 2　Photoshop 分层制作

在可写的解压目录中，先保存工作。通过 Photoshop 的“文件 → 脚本 → 浏览”运行 [demo.jsx](../scripts/art/demo.jsx)。它以圆盘和金属铭牌示范构图与做旧，目标为 outputs 下的新目录。不要单独运行被包含的模块。脚本会暂时切换标尺单位和对话框显示，结束时尝试恢复。当前公开版做过展开后的语法检查，尚未在 Photoshop 中实跑。

- [build.jsx](../scripts/art/build.jsx) 负责逐层放置、裁切、缩放、旋转、饱和度和透明度，写出分层 PSD 和 PNG。只能用自有输入。旧工程专属图层样式预设已移除。
- [modern.jsx](../scripts/art/modern.jsx) 处理遮罩、剪贴、投影、印刷线、颗粒、烟雾等。复用示例时按从下到上的顺序改 layers。x、y 表示中心，w、h 表示适配范围，points 是多边形坐标。
- [material.jsx](../scripts/art/material.jsx) 支持 metal、cloth、paper、skin、mist。darkArea 和 litArea 由画师按最终画布标多边形，先核对遮挡。
- [patina.jsx](../scripts/art/patina.jsx) 读取第一阶段的 PSD，保留原构图为智能对象。textures 按文件名、裁切左上角、边长、高反差半径、层名、不透明度排列。beam 可选，依次填写光源与终点坐标、颜色、宽度、光束强度、光晕强度、半径。无明确光源就省略。

## 3　查旗缘，再决定是否修改

~~~sh
node scripts/art/fringe.cjs before.png after.png review
node scripts/art/fringe.cjs before.png after.png repair --cloth cloth.png --projection ink.png --allow allowed.png --protect protected.png
~~~

[检查器](../scripts/art/detect.cjs) 比较母版和新稿的颜色差，要求尺寸与 Alpha 完全相同。所有蒙版按透明度判断，透明为关，非零为开。黑白 RGB 图不能代替蒙版。cloth 表示布面，projection 是真实投影，allow 限定可改区域，protect 优先阻止修改。保留投影有助于识别本应存在的红色印花。

无 allow 时只出 review.png 和 report.json。黄点待审，青点表示已调整。报告用从零开始的行优先像素序号。提供 allow 后另出 result.png。审阅图着色仅用于定位。算法不会替画师区分所有正确红色，先小范围试用，检查金边和图案。公开版不含内部逐像素白名单。

## 4　像素徽记、PSD 与 DDS

~~~sh
python -B scripts/art/pixel_check.py mark.png --size 32 32 --source palette.png
python -B scripts/art/inspect_psd.py study.psd
python -B scripts/art/export.py work/approved work/dds --require-psd
~~~

- 像素检查仅适用于有镂空且包含不透明实色的 RGBA PNG。半透明摄影图不走此项。色表只取完全不透明的像素。
- PSD 检查器读取普通 PSD v1 的图层记录、蒙版标记和部分效果键。输出可能含私人图层名，请留在本地。它不渲染智能对象。
- 导出器检查输入目录第一层的透明 RGBA PNG，若存在同名 PSD 则核对画布与图层记录。要求强制配对时加 --require-psd。输出无压缩 DDS，回读比较 RGBA 并写 QA.json。check_edge 提醒检查贴边。失败时保留已有输出供定位，修复后另选新目录。需要特定压缩或 mipmap 的槽位另行处理。

## 5　公开范围

历史修订、批次重放、私有预设、工程索引和部署脚本与特定母版及目录绑定，未整包搬运。社区 PSD、游戏原图、旗样、人物、地图、教程附件及定稿缺少独立再分发依据或可能透露未公开内容，未随工具提供。请仅分享已核实权利和公开范围的文件。
