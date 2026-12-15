---
name: 01-wechat-layout
description: 零一公众号排版。把素材写成有零一玩家视角的中文公众号稿，审改空话和失实表达，或原文不动只做排版。支持从参考图提取风格、同稿多版预览、公众号长图与封面、微信聊天匿名处理和高清分段导出。适合活动回顾、招募、项目文章、人物和随笔。无需公众号账号，不负责上线发布。
license: GPL-3.0
---

# 零一公众号排版

先判断是写稿、润色、只排版还是局部修改。尊重作者指定的范围、身份、语气和已确认版本。只写稿就交付可直接阅读的正文。只排版就锁定字句、标点、数字与段落顺序，另列疑点。不要自行加人物、署名、宣传口号或招募信息。

## 写或改

动笔先读[零一写作手册](references/voice.md)。把可核实的材料、逐字引文、作者判断和未知项分开。用一件有根据的小事撑起一个判断，写清它对人有什么影响、在什么条件下才成立。保留作者实际说过的用词，别借第一人称虚构经历。

材料不足时先写能成立的部分。缺口影响核心结论才追问。允许用明确标注的假设解释方法。逐项查数字、引语、因果和承诺，复读一遍，删去能套在任何活动上的句子。文中能看出谁做了选择、谁给了反馈、什么值得接着做，就不必另讲一段品牌理念。

## 选版

读[版式图谱](references/styles.md)。有参考图先看原图，提取构图、图文比例、字形、光色与阅读顺序，说明匹配点。若参考明显超出现有主题，可在项目副本中另写 CSS 或使用已授权图像。不要贴入参考截图、原图文字、水印和别家的标志。

- 没指定样式，按体裁一次给三款完整实图，指出最适合的一款和具体理由。用户想挑全套就用 `--themes all`。给出名称或编号时只做指定版，编号按当次选样页顺序解释。
- 同一轮用同一份定稿。换风格可以改变构图和层级。旧清单的 `variants` 用来只换强调色。要求仅改局部，先保留原清单与已确认的 PNG，再单独改动指定部分。
- 优先保留真实图。遇到截图、附件、聊天，先读[素材与隐私](references/source-privacy.md)。未经核实的转述不能做成对话气泡。品牌图形只用正式资产，授权之外的个人稿不加社区标识。

## 制作与交付

在任务目录保存 UTF-8 稿件和输出，不把私人稿件放进 Skill 或代码仓库。以下命令从本 Skill 目录执行，用实际稿件和输出路径替换示例。Python 3.10+，有 uv 时可用 `uv run --python 3.12 --no-project --with-requirements requirements.txt python` 代替 `python`。依赖与 Chrome 查找方法见[输入与导出](references/manifest.md)。

```bash
python scripts/render_longimage.py --article examples/player.md --check-text
python scripts/render_longimage.py --article examples/player.md --genre essay --out outputs
python scripts/render_longimage.py --manifest examples/recruit.json --themes tide,violet,arch --out outputs
```

短稿格式看[示例](examples/player.md)，标记只在行首生效，正文按空行分段。复杂图文、精确改字、保护区和署名用 [JSON](references/manifest.md)。按需运行文字复查，逐条判断，有意义的原句可以保留。脚本只找疑点，写作与终审由你负责。

交付前看 PNG 首尾、正文、最密段、图片边缘和每个隐私区。核实报告中的正文一致性、图片放大率和切片。报告的 short_last_line_blocks 会列出疑似孤行。只排版时通过版心或字号调整，不为凑行删字。提供选样页、推荐版完整 PNG、稿件与所需切片。分享选样页时连同关联文件打包，单版 HTML 可独立查看。未在微信后台预览就说明。不要自动发送或发布。
