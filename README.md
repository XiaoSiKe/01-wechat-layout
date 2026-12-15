<h1 align="center">📰 零一公众号排版</h1>

<p align="center">从一件小事写起。用十种版式，读同一篇文章。</p>

<p align="center"><a href="https://github.com/XiaoSiKe/01-wechat-layout/releases/latest/download/01-wechat-layout.zip">下载 Skill</a> · <a href="https://github.com/XiaoSiKe/01-wechat-layout/releases/latest/download/player-gallery.zip">下载十版样稿</a> · <a href="#安装">安装</a> · <a href="#怎么用">怎么用</a> · <a href="01-wechat-layout/references/voice.md">零一写作手册</a></p>

<p align="center"><img src="docs/themes.jpg" alt="《地图上那棵树》十种排版的首屏对照，包含黑白、红黑、青蓝、紫夜、线稿、宋体画册、技术图解和自然纸色" width="100%"></p>

> [!IMPORTANT]
> 想先看效果，下载十版样稿并完整解压，打开 <code>player-gallery.html</code>。勾选喜欢的款式，点「只看勾选」。用「翻到」跳到同一节，再开「同步滚动」对照正文。写稿和改稿由使用 Skill 的助手完成，渲染器在本地生成图片，不会把文章发到公众号。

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

[《地图上那棵树》](01-wechat-layout/examples/player.md) 写了一次假想的试用。画地图的人嫌树冠遮住了楼名，把香樟删了。朋友找不到路，他伸手一指，脱口而出的第一句却是“绕过那棵大香樟”。

文章写到这里，画地图的人决定去给门拍张照。

> 可要是朋友已经看得见那块绿漆，他还用得着这张照片吗？
>
> 你举着手机往回走，一直退到刚才鼠标兜圈的地方。

![同一节在星际原刊、银盐画册和林间来信中的实际排版，展示摘句、插画与图注](docs/reading.jpg)

到了文末，谁该在这张地图上署名，读者或许已经有了答案。

- [零一写作手册](01-wechat-layout/references/voice.md) 讲怎样从素材里辨出玩家的选择、队友的贡献和还没有得到验证的判断。
- [中文改稿练习](01-wechat-layout/references/revision.md) 用同一组事实演示如何调语序、保留迟疑、缩小结论，也讲一句话说到哪里可以停。
- 文字复查会提示重复起句、整段复述、过度推论和套话，原文保持不动。它不能判断文章由谁写成。真实聊天另需[逐张核实授权与隐私](01-wechat-layout/references/source-privacy.md)。

## 带着自己的照片来排

在稿件里用 `@cover` 指定首图，`@plate` 插入正文大图，`@caption` 写图注，`@coda` 留一句收尾。每项都可省略。封面和插图会保留照片比例。只想排原文，交给助手时说明“只排版，不改字”。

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
