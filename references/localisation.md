# 中文本地化交付

按任务选择路径。仅在对话中交稿就给可粘贴的内容，片段无需重复语言头。查错、原文对照用 `check`，排版预览用 `render --dry-run`，两者均只读。导出文件须指定独立交付路径。原文中的疑点列出键、位置、原文、问题和拟改，获批后限指定范围处理。不要用导出程序重建带注释的源文件。

## 草稿

通用稿逐键给出，可与 [内阁稿](people.md) 共用一个 JSON。已有键按原文保留，新键标为拟用名，不能从键尾推断职务。

```json
{"entries":[{"key":"KOM_example","value":"§Y标题§!"},{"key":"KOM_example_desc","value":"第一段。\n\n第二段。"}]}
```

内阁稿用 `{"cabinet":[...]}`，每项含 key、entry、draft。姓名只作固定资料，若需游戏姓名键，另列 entries。原称号明确保留时放入 entry.epithet。draft 只放 epithet、body 及可选 claims。body 不含头部或颜色，解码后使用真实空行分段。脚本按下式一次性转义，分隔线恰为 14 个 ASCII 短横线。

```text
§Y称号\n职务\n意识形态§!\n--------------\n§L正文§!
```

## 执行

命令以 Skill 目录为基准。实际路径有空格或方括号时加引号。

```text
python scripts/localisation.py render --in draft.json --dry-run
python scripts/localisation.py check --file draft_l_simp_chinese.yml
python scripts/localisation.py check --file draft_l_simp_chinese.yml --against old.yml --scope exact --cabinet-key KOM_example_hog_desc --keep-epithet
python scripts/localisation.py render --in people.json --require-evidence --against old.yml --gfx icons.gfx --out KOM_people_l_simp_chinese.yml
```

- 检查双引号子集、数字版本号、整行与行尾 # 注释、UTF-8 BOM、语言头、重复键、换行及成对颜色。其他写法请核对游戏原文，超出解析范围的行不据此定性。报告 line 从 1 起，offset 从 0 起，按解码后单条文本计。仅当 errors 为空，才允许导出。warnings 和 signals 供人工选读，达标原稿可以不改。
- `--against` 校对原文。默认 subset 要求交付片段的每个键在原文中唯一存在，exact 另查漏键。subset 中能明确归到其他键的原文语法异常仅提醒，目标键异常、归属不明、编码问题及 exact 全量核对仍会阻断。仅增补的新键另检。逐键保护常见 `[KOM.GetFlag]`、`[?var^0]`、`$RIGHT|+=%2$`、`£icon` 等标记的拼写与数量，以及签名等尾空格。词序允许调整，颜色序列变动仅提醒。人工核实标记对应的词、分支语义、特殊宏与新增图标的授权。
- `--cabinet-key` 可重复，明确哪些键采用上述内阁格式，render 从 cabinet 自动识别。对照检查职务和意识形态，可从旧两行头部补称号，`--keep-epithet` 额外锁定原有称号。未指定的通用条目不检查内阁结构。姓名键和其他固定文案另作逐字对读。
- `--gfx` 可重复，扫描指定 UTF-8 .gfx 的 name 声明。只传子模组文件可能漏掉本体注册，未命中默认提示。仅当资料齐全时使用 `--strict-gfx` 阻断未命中项。未提供时报告 unchecked。图标含义、贴图、颜色在当前版本的定义及游戏显示需另行核对。禁止凭文件名猜配图或自行剥掉颜色前缀。
- `--require-evidence` 仅用于结构化内阁稿，要求有来源、事实和正文声明，引用的事实状态为 supported。纯标点、纯图标或变量的声明无效。按 sources.py 排除明确撤销、待审、样例等标记的资料，未命中排除词不表示已采纳。混投时 evidence_scope 中 checked_keys 列出经结构核对的内阁键，unchecked_keys 标示未覆盖键（含通用 entries）。另查 errors 确认失败原因。显式指定内阁键须接受结构化核对。语义、时代与路线适用性仍交人判断。字数段数建议只统计正文，同色嵌套和跨篇重复只提示。格式通过不代表完成考据、独立审稿或实机测试。
- `--out` 输出带 BOM 的中文 .yml，二次解析成功后会替换同名目标。选新文件名并保护原稿、已通过稿和用户审批范围。禁止把输入或对照文件当作导出目标。
- 内阁 render 可加 `--kb-root 可信工程目录`，与本次 brief 使用同一来源。缺省用随包规则。比对报告 provenance 中的两份资料指纹，若中途改变，先核对再继续。通用排版不加载人物规则。
