# TNO 文案工坊 · tno-writing

**v0.1.0** · [审美判断与反套路练习](references/aesthetics.md) · [十个改稿案例](references/revisions.md) · [协作交接](HANDOFF.md) · [授权说明](LICENSE)

为《钢铁雄心 IV》The New Order 与子模组撰写中文文案的非官方工作流。作者可以独立使用写作手册，也可以把它交给支持 SKILL.md 的助手。五个 Python 工具负责查找资料、整理分支和检查交稿，不调用模型或在线服务。

## 从一张调车单开始

> 调车单送到了。站长把它压在玻璃板下，正好盖住了粮车的发车时刻。
>
> “要几节？”
>
> “就那两节。”抢修队长指了指站台。扛着粮袋的脚夫已经在车门口排起了队。

接下来，玩家可以把车厢交给抢修队，也可以按原计划发粮车。把开头改成“粮车误点了”，就等于在玩家按下按钮之前写死了一种结果。这个虚构练习展示了整套方法的出发点——**写之前先确定谁知道什么、玩家还没做什么决定。**

[原稿和选项](examples/mod/localisation/simp_chinese/demo_l_simp_chinese.yml) · [委托](examples/request.json) · [分支](examples/paths.json) · [交稿](examples/draft.json)

## 五分钟试跑

下载并解压仓库，在包含 SKILL.md 的目录打开终端。建议 Python 3.11 或更高版本，无需安装第三方包。Windows 若使用 Python 启动器，可将 python 换成 py -3。

~~~sh
python -B tests/smoke.py
python -B scripts/context.py brief event_desc --mode scene
python -B scripts/continuity.py examples/paths.json
python -B scripts/continuity.py examples/paths.json --path 甲
~~~

完整测试应输出六行 OK。第三条命令中只有收到调车单这一事实属于两条路径。第四条选定甲线后，才可写车厢调给抢修队。路径由编辑明确列出，脚本不会运行游戏引擎。

## 按角色使用

| 工作 | 从哪里开始 | 要交出什么 |
|---|---|---|
| 策划与考据 | [材料取舍](references/evidence.md) · [剧情](references/dramaturgy.md) · [分支](references/continuity.md) | 已裁定事实、冲突、可见信息与待定内容 |
| 作者 | [写作流程](references/workflow.md) · [声音](references/voice.md) · [载体](references/genres.md) · [人物](references/people.md) | 正文、选项、需要确认的最小缺口 |
| 编辑 | [虚构短例](references/examples.md) · [复核](references/review.md) | 具体原句、影响和可执行改法 |
| 实装与测试 | [本地化](references/localisation.md) | 键、格式、变量、分支与界面验收记录 |

**只想写一篇**，先读 [SKILL.md](SKILL.md)，按载体挑一节即可。**多人或多个对话协作**，用[交接单](HANDOFF.md)传递决定。**接入助手**，把本仓库作为独立技能目录，保留 scripts、references 和 agents 的相对位置。已有同名技能请先另存，避免覆盖。

可以直接把下面这段委托交给助手。

> 使用 tno-writing，阅读 examples 下的原稿、委托和分支。保留“调车单送到了。”，写一个可接两个选项的事件正文。只在对话里交稿，不写回模组。另说明两条分支各自允许补写的结果。

## 在自己的模组中取材

~~~sh
python -B scripts/sources.py --mod "<本地模组根目录>" --key "<实际本地化键>"
python -B scripts/context.py brief law_desc --mode statute
python -B scripts/context.py brief law_desc --mode overview
python -B scripts/localisation.py check --file "<待检文件.yml>" --against "<旧版.yml>" --scope exact
~~~

用实际路径替换尖括号内容。检索器会排除 examples、outputs、backup 等目录，避免把练习、交付物和备份当作设定证据。找不到来源时先核对路径。法条写权限和条件，制度概述可跟着一件事写它如何运转。篇幅建议允许按界面和委托覆盖。

## 交稿与审读

以下示例使用 PowerShell 7 或支持 UTF-8 重定向的终端。快照可能包含本机路径和原文，请留在本地。

~~~sh
python -B scripts/edition.py prepare examples/request.json > snapshot.json
python -B scripts/edition.py check snapshot.json examples/draft.json
python -B scripts/edition.py handoff snapshot.json examples/draft.json r2 demo.1.d
~~~

看到 `needs_review` 表示仍待编辑审读。改动受保护的首句，再运行 check，错误会列在对应键下。独立复核的分工和回执格式见[复核手册](references/review.md)。小改可以直接完成，只有需要复现裁定时才冻结快照。

## 范围和贡献

本仓库只提供通用规则、工具及虚构练习，未附带游戏、模组语料、路线专档或内部工程。使用者自行提供有权使用的材料。项目与游戏开发商及 TNO 制作组无官方隶属关系。

提交改进请附一个最小的虚构例子，说明哪种稿件会受影响，运行上面的测试，并确认差异中没有真实委托、个人路径、账号信息或未发布剧情。脚本通过不能替代文学判断、史实核查和游戏内验证。
