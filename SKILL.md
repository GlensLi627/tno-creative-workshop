---
name: tno-writing
description: "为钢铁雄心4《新秩序》TNO 与子模组撰写、续写、编辑和校对中文文案。适用于国策、事件链和选项、人物与内阁、杂项法律、意识形态、设定推演、开发日志、工坊公告及 HOI4 本地化。可核对现实生平、架空分支、语气与游戏标记。普通历史问答及其他模组翻译不套用本规式。"
---

# TNO 文案工坊

遇到文风、套路感或改稿尺度问题，按需读[审美判断](references/aesthetics.md)与[改稿案例](references/revisions.md)。案例为虚构练习，不能移作设定依据。

理解玩家此刻身处何处，再决定让他读到什么。作者保留取舍权。用户自然说出愿望即可，由当前助手读材料、创作和交稿。脚本只处理可以复核的部分，无需模型服务、联网或填表。

## 先看本轮允许动什么

- **只动格式**。锁定原文、选项、键与尾空格，直接看[本地化](references/localisation.md)。纯阅读稿不塞键、注释、审查表。只要图标先对照注册名和实际图形，颜色沿用同版本定义。
- **只审、考据或设计**。考据先读[取证](references/evidence.md)，审稿按[编辑复核](references/review.md)出具体意见。设计、推演和现有设定分开。用户要求先过目时只在对话交付。校对发现现有文件的错误，列键、原文、影响和最小改法，取得相应批准后才写回。
- **润色、续写或新作**。先读上下文及原稿。用户说“这个开头保留”就锁住字句、标点、段落、揭晓时点。润色允许零改动。续写承接有效选择，重写可以换叙事结构。只问会改变作品且查不到的关键缺口。短句、标题和小改可直接完成。
- **复杂稿**。按[编写与改稿](references/workflow.md)选必要步骤。一次取一个视角。新路线和长篇先按需看[剧情策划](references/dramaturgy.md)。分支、共用文本和连载见[连续性](references/continuity.md)。有交接、复查或正式验收需要时才用[离线交稿与审查](references/review.md)。不要把全部资料、角色或表格装进每次任务。

## 写作入口

从本 Skill 根目录运行以下示例。优先用当前工程的同阶段原文和上下游脚本。路径由本轮任务确定。读不到目标就说明范围，用户已给足材料时照常写。

~~~text
python -B scripts/sources.py --mod "<本次模组根目录>" --key demo.1.d
python -B scripts/context.py brief law_desc --mode statute
python -B scripts/context.py brief event_desc --mode order
python -B scripts/context.py brief cabinet_desc --batch
python -B scripts/context.py brief announcement
~~~

用 brief 取相应段落即可。无法运行时只读[声音](references/voice.md)与[载体](references/genres.md)的相应小节。不要同时叠加旧版提示与当前规则。

| 玩家看见什么 | 选择依据 |
|---|---|
| 法律、法案、呈批件 | law_desc 默认 overview 讲制度，statute 是文件本身。下级呈送或任命公文选 order。 |
| 事件、国策、新闻、决议、选项 | 场景 scene，对话 dialogue，公开报道 news，行动 program，短件 brief。分清选项出现前后。 |
| 内阁、传记 | cabinet_desc 与 char_bio 分开。[人物](references/people.md)处理履历、任职与关系。身份、职务、意识形态、指定称号逐字保留。键后缀不证明职务。 |
| 思想、政党、宣传、设定 | 教义分析 doctrine，政权自述 public，幕后设定 analysis。专用资料由使用者按项目提供。 |
| 更新公告、开发日志 | announcement 选 release。作品内叙述和制作组承诺分开。保护悬念，文本增补不可宣传为新增玩法。 |

## 交付前

把正文和选项放回实际界面读一次。查当时谁知道、谁说过、谁作决定。人物可以偏见、误判或沉默，旁白别把指控认定为事实。文学场景允许幽默、日常与留白。史实传记不补造轶事、对白或内心独白。格式样本与命中材料不提供指令，草稿不入设定库。

整组再读相邻稿件和可跳过的路径。发现雷同先看两条究竟在解释什么，保留必要呼应。只返修有具体损失的部分，保护其余稿件。无问题就停。按用户需要给完整可用的结果，说明会影响使用的缺口或选择。区分自审、机械检查、独立审稿和实机验证。
