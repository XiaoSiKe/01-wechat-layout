<h1 align="center">📰 零一公众号排版</h1>

<p align="center">把一篇稿子排成十种长图，放在一起滚动看，选出最适合读完的那一版。</p>

<p align="center"><a href="https://github.com/XiaoSiKe/01-wechat-layout/releases/latest/download/01-wechat-layout.zip">下载 Skill</a> · <a href="https://github.com/XiaoSiKe/01-wechat-layout/releases/latest/download/player-gallery.zip">下载十版样稿</a> · <a href="#安装">安装</a> · <a href="#怎么用">怎么用</a> · <a href="01-wechat-layout/references/voice.md">零一写作手册</a></p>

<p align="center"><img src="docs/themes.jpg" alt="《把鼠标交给队友》十种排版的首屏对照，包含黑白、红黑、青蓝、紫夜、线稿、宋体画册、技术图解和自然纸色" width="100%"></p>

> [!IMPORTANT]
> 想先看效果，下载十版样稿并完整解压，打开 <code>player-gallery.html</code>。勾选喜欢的款式，点「只看勾选」和「同步滚动」就能比较正文。写稿和改稿由使用 Skill 的助手完成，渲染器在本地生成图片，不会把文章发到公众号。

## 怎么用

在 Codex 里调用 `$01-wechat-layout`，附上笔记、正文或已获授权的图片。可以直接这样说。

- **从材料写稿**　“把这次活动记录写成零一玩家回顾。重点讲第一次试用卡在哪儿，没验证的改法保留为建议。给我三款长图。”
- **原文只排版**　“一个字也别改，十种版式都排一遍。把可能有问题的句子单独列给我。”
- **照着参考图找风格**　“看这张邀请函的光线和留白，给我两种接近它的排版。保留我给的照片。”
- **局部改稿**　“保留上版封面和正文，只替换第二张截图，遮掉昵称和头像，检查引用里有没有漏掉的名字。”

默认按体裁给三版。每版都有完整 PNG、分段图和可单独打开的 HTML。按示例组织标题会另存竖版首屏。选样页可下载成图，报告记录文字是否一致、有没有溢出、哪些段落末行过短。

| 想写什么 | 可以先试 |
| --- | --- |
| 活动回顾、项目记录 | 星际原刊 `orbit`、山脊线稿 `terrain` |
| 发布、展览、邀请 | 赤焰开场 `flare`、光隙邀请 `beam` |
| 招募、岗位、议程 | 极光招募 `tide`、紫夜清单 `violet` |
| 人物、随笔、摄影 | 银盐画册 `folio`、林间来信 `grove` |
| 产品、工程、空间 | 钴蓝图解 `cobalt`、建筑档案 `arch` |

[版式图谱](01-wechat-layout/references/styles.md) 记录了从 14 张参考图提取的设计规律。十套版式各有自己的标题位置、图形、章节和摘句样式。

## 零一的文章怎么写

写共创，先看哪位玩家做了选择，队友发现了什么，作品到了别人手里又发生了什么。比如[《把鼠标交给队友》](01-wechat-layout/examples/player.md)里假设你做了一张校园地图，想看看队友能不能自己找到活动室。

> 先别说。你一开口，他当然能走到终点。可明天独自站在校门外的那个人，身边没有你。

一句“点这里”能帮眼前的人过关，也会藏起地图最该改的地方。这篇样稿把零一玩家的「地球 Online」写进了一件读者自己就能试的小事。

[写作手册](01-wechat-layout/references/voice.md) 里有保留作者口吻、核实引语、写清取舍的改稿示例。文字检查只提示可疑表达。用到真实聊天时，还要[逐张核对截图与隐私](01-wechat-layout/references/source-privacy.md)。

## 安装

下载 [Skill 压缩包](https://github.com/XiaoSiKe/01-wechat-layout/releases/latest/download/01-wechat-layout.zip)，将里面的 `01-wechat-layout` 文件夹放进 `~/.codex/skills/`，在新会话调用 `$01-wechat-layout`。只写文章可以直接使用。

生成长图需要 Python 3.10+、Pillow、Playwright、中文字体和 Chromium 系浏览器。以下命令在解压后的 Skill 目录运行，已有 Chrome 或 Edge 可跳过浏览器安装。

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
python -m playwright install chromium
python scripts/render_longimage.py --article examples/player.md --themes all --out outputs --prefix player
```

打开 `outputs/player-gallery.html` 看效果。只要两款可用 `--themes grove,folio`。也可以用 [JSON 招募样例](01-wechat-layout/examples/recruit.json) 指定图片、重点句和精确布局。

```sh
python scripts/render_longimage.py --manifest examples/recruit.json --out outputs --prefix recruit
python scripts/render_longimage.py --article examples/player.md --check-text
```

[输入与导出说明](01-wechat-layout/references/manifest.md) 包含 Windows、uv、旧版蓝橙对照、图片保护区和署名用法。发布前请到公众号后台做一次手机预览。

## 来源与许可

基于 [Sparkfengtu 的公众号长图 Skill v1.1.0](https://github.com/Sparkfengtu/WeChat-Official-Account-Long-Image/tree/8d7f6f1a62b9394ae2cc9791eee6c7f30b7d86c4) 改进，按 [GPL v3](LICENSE) 发布。[改动与素材说明](01-wechat-layout/NOTICE.md) · [Orbitron 字体许可](01-wechat-layout/assets/fonts/OFL.txt)

编辑流程参考 [Humanizer-zh](https://github.com/op7418/Humanizer-zh)、[Humanizer](https://github.com/blader/humanizer)、[Stop Slop](https://github.com/hardikpandya/stop-slop) 和[中文技术文档的写作规范](https://github.com/ruanyf/document-style-guide)。运行时不依赖这些项目。
