# 输入与导出

2026-12-16 更新。兼容上游 v1.1.0 的双色清单。使用 Python 3.10+ 和一款 Chromium 系浏览器。中文字体从系统读取，精确复现请用同一字体环境。Linux 需有中文字库，例如 Noto CJK。首次可在 Skill 目录建立独立环境。

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
python -m playwright install chromium
python scripts/render_longimage.py --list-themes
```

已有 Chrome 或 Edge 可以跳过浏览器安装。Windows 用 `.venv\Scripts\python.exe` 替代上面的 python。机器已有 uv 及可用浏览器时也可以直接运行。

```sh
uv run --python 3.12 --no-project --with-requirements requirements.txt python scripts/render_longimage.py --article examples/player.md --genre essay --out outputs
```

## 文章输入

`--article` 接受 UTF-8 的简化 Markdown，见 [player.md](../examples/player.md)。用 `# ` 标题一次、`## ` 小节、`> ` 摘句、`![图注](相对路径)` 单独一行插入本地图片。图注在此处是 alt，若需要印在图下另写 `@caption 图注`。空行分段，段内的换行保留。行首可用 `@latin 英文刊头`、`@label 栏目`、`@intro 导语`、`@note 备注`。单行 `@logo` 和 `@signoff` 按需使用。其余标记（如行内加粗、网址、表格）按字面排出。已有其他格式的稿件，先按原文逐块转 JSON 并逐字核对。

- `--check-text` 仅输出待复查的段落位置和提示，不截图，不改稿。空数组只表示没找到预设模式。复查会略过已核对的聊天及成对中文引号里的文字，不能替代引语核查。
- `--genre review|recruit|launch|essay|tech|gallery` 选推荐组。默认回顾。指定 `--themes all` 做十版，或用 `--themes grove,folio` 自选。一次选一版也可。
- `--out` 默认为 outputs，`--prefix` 默认为 longimage。同名文件会覆盖，换稿请分目录。选样页 `前缀-gallery.html` 支持勾选对比和同步滚动，需连同关联文件一起保留。各版 HTML 内嵌图片和 Orbitron，中文字体依赖阅读设备。以 PNG 为交付定稿。
- 主题首节按可选的 logo、latin、label 等刊头块，接一个 title，再接导语或正文。遵循此顺序会另存竖版首屏 PNG。横版分享封面需根据目标比例另排。第一节无标题或标题前已有正文时保留顺序，不自动生成封面。
- 文本比较基于渲染后的内容、图像替代文本和原有换行，排除装饰序号。`content_identical` 要为 true。主题之间允许尺寸和排版变化，`layout_identical` 和 `comparison_identical` 可能为 false。 `short_last_line_blocks` 用全文从 1 起算的块号列出标题、正文、导语、摘句、收尾和备注里自动换行后尾行不足三个非标点字符的段落。人工换行仍需目视确认。手动比对原稿，检查字形缺失、遮挡、装饰序号、隐私和素材本身。

## 看样与定稿

- `--portable` 额外生成 `前缀-preview.html`，把预览用 JPEG 嵌入一个文件，不需要联网或原图目录。仅含成品预览，不附文字检查报告。成品本身仍包含稿件和图像，按原文的分享权限处理。下载的预览图宽度最多 750 像素，发布用原始 PNG。
- 四版以上且都有封面时，先显示封面总览。点封面单独阅读，左右键或箭头在相近的阅读位置换版，Esc 关闭。在总览勾选后点「只看勾选」直接进入正文对读。三版以内默认进入正文对读。
- 新主题在浏览器加载字体后测量文字。标题、章节、导语、摘句、结尾及短正文按中文词组与标点尝试调整分行，报告的 `typeset_blocks` 是实际调整过的块数。标题构图见 `cover_composition`。竖题、手动换行、高亮、已绑定的短语、含网址或超过 180 字符的整块保留原排法。
- JSON 顶层可用 `"keep_phrases": ["校园开放日", "南门活动中心"]` 保护本篇容易拆开的专名，超出版心时仍需换行。特定位置必须同排用单个 run 的 `keep`。不要为了排得整齐而改写术语。

## 图片与结尾

```md
@cover ![树影](@skill/assets/backgrounds/grove.jpg)
# 地图上那棵树

@intro 画到最后，你把香樟删了。树冠太大，遮住了楼名。

@plate ![半开的绿门](@skill/examples/side-door.jpg)
@caption 院子里，香樟树下。　／　AI 示意插画

@coda 「快到了说一声，我下楼接你。」
```

- `@cover` 每篇最多一次，替换内置主题绘图，按原比例展示。普通稿件写相对路径，例如 `@cover ![封面](images/cover.jpg)`。JSON 用顶层 `"cover_image":{"src":"images/cover.jpg","alt":"封面"}`。限新主题使用，首节标题须在正文之前。不要同时指定首节背景与封面图，以免干扰阅读。
- `@plate` 是按主题排放的正文图，JSON 中用 `"type":"plate"` 配合 src、alt 和可选裁剪参数。和普通 image 的区别是左右伸出、边框、图注位置由主题决定。要求精确宽度用 image。未经编辑的相机照片按方向信息显示。使用裁剪、遮挡、模糊等坐标时则沿用旧清单的原始像素坐标，先核实方向。
- `@coda` 是结尾的一段正文，JSON 中用 `"type":"coda"` 和 text。它不会自动添加署名或标语。
- 选样页「翻到」可定位导语、章节、插图、结尾。点「同步滚动」会按段落坐标对齐各版，接近文末时受剩余高度限制。点击「原图」复核细节。

## 结构化输入

`--manifest` 使用 [JSON 清单](../examples/recruit.json)。推荐宽度 750、倍率 2，默认输出宽 1500。文件相对于清单目录，`@skill/` 相对于 Skill 根目录。只接受已核实的本地文件路径。HTML 会内嵌处理后的图片，报告也会包含署名和疑点片段，不对外分发私人工作文件。

主题优先级依次是命令行 `--themes`、清单的 `themes` 数组、旧式 `variants`、体裁推荐。以下最小结构走旧式蓝橙同版比较，必须换成已确认的实际署名。只改强调色时脚本还会校验相同布局和像素尺寸。迁移到新主题时用 `"themes": ["orbit","cobalt"]` 替换 variants。

```json
{
  "width": 750, "scale": 2,
  "variants": [{"name":"blue","accent":"#64B5FF"},{"name":"orange","accent":"#FFAA64"}],
  "credits": {"content":"示例作者","review":"示例审核"},
  "sections": [
    {"id":"opening","blocks":[
      {"type":"logo"},
      {"type":"title","runs":[{"text":"第一次"},{"text":"试用","highlight":true}]},
      {"type":"intro","text":"他找到了楼，没找到门。"}
    ]},
    {"id":"closing","blocks":[{"type":"signature"}]}
  ]
}
```

## 原生文字块

支持 `title`、`heading`、`body`、`intro`、`note`、`label`、`caption`、`latin`、`logo`、`image`、`pull`、`signoff`、`signature`。

文字用 `text` 或 `runs`；runs 项含 `text`、`highlight`。要让一个短名称或数字与单位同行，可写 `{"text":"地球 Online","keep":true}`，过长则可能溢出。换行写 `\n`。渲染器转义HTML，不能在字符串嵌任意标签。可用 `margin_top` 调整间距；正文可改 `size`，标语随正文底色选色。`intro` 适合事实自然分行，第二段形式可用 `note`。

`@logo` 或 `{"type":"logo"}` 自动在浅底使用透明黑色横标、深底使用透明白色横标，不加底框。林间来信默认在深色林荫上用白标，指定独立封面图后在浅纸色刊头用黑标。自定义 section 背景按标志区域取样。报告中的 `logo_inks` 记录用色。显式指定 logo.src 时沿用原素材。

`signature` 原生输出中文标语、英文原字标和两行署名。若使用，放在最后一次，需提供已确认的 credits.content 和 credits.review。仅需品牌收尾用 `signoff`，普通文章可两者都不放。

两种收尾都以正文底色为准。银盐画册、钴蓝图解、林间来信、建筑档案沿用正文纸色，中文和英文字标均为黑色，署名用次级文字色。深色主题与旧式双色对照保留黑底白字。

## 图像块

- `src`：原图；`crop`：[左、上、右、下] 原像素，裁剪不拉伸。
- `redactions`：`[{"rect":[l,t,r,b],"fill":"#1f1f1f"}]`，原图坐标覆盖身份。
- `blurs`：`[{"rect":[l,t,r,b],"radius":20}]`，原图坐标强模糊。
- `transparent_black`：裁后图的页面黑底透明。`protect`：[l,t,r,b]列表，**裁后坐标**，保护真实视频等黑色内容。必须先查看原图，不能泛用示例坐标。
- `width`：CSS宽，可692略超正文版心，仍不可超页面。高度按原比例。
- `alt`：说明来源；不会作为视觉隐私标签显示。

## 背景

相对于所在 section 放在正文后层，`top`、`height`为CSS像素；图片按cover显示，默认渐隐上下边缘。`crop`可从同一已认可AI背景选择不同区域。`opacity`以可见又可读为准，一般0.25–0.7。`flip`仅水平翻转背景，不翻转文字／截图。

## 导出与检查

传 `--browser` 或设置 `LONGIMAGE_BROWSER`；否则查找已安装的 Playwright Chromium、macOS 或 Windows 上的 Chrome / Edge 以及 PATH 中的 Chromium / Chrome。脚本不自动安装软件、不全局安装字体。

每版输出PNG、HTML、自然分段图；汇总 `前缀-render-report.json` 包含实际尺寸、标题字重、口号颜色、署名、溢出、文字哈希和布局一致性。`--slice-height` 是希望的分段上限，实际选择最近完整文字块／素材边界。若单个素材高于目标，不硬切它。

## 微信消息和深灰底色

以下为独立的 blocks 示例。坐标只示意，必须根据自己的图片重新测量。

```json
[
  {"type":"image","src":"chat.png","width":686,
   "redactions":[{"rect":[92,20,344,60],"fill":"#1e1e1f"}],
   "blurs":[{"rect":[26,36,82,92],"radius":24}],
   "crop":[15,20,661,626],"page_color":"#1e1e1f",
   "protect":[[369,468,442,541]],"glow":true},
  {"type":"wechat_text","side":"left","verified":true,
   "avatar":{"src":"chat.png","crop":[26,36,82,92]},
   "label":"#每日输出","text":"示例文字，请换成已逐字核对的原文。"}
]
```

- page_color 精确匹配 RGB，不能同时用 transparent_black。必须显式提供裁后 protect；确认没有内部素材才写空数组。glow 可选，在图层下加随强调色渐隐的光晕。透明区下方仍需有可见背景。
- wechat_text 仅供确认过文字的单条消息。verified 是操作者的核对声明，渲染器不识字。side 支持 left 和 right。label、avatar 可选，头像按原图坐标裁切并强模糊。text 保留换行并转义 HTML。附件与引用用匿名原图保留。
- 报告 image_scales 按图片块顺序记录原始裁后宽度、导出宽度和放大倍数；page_color_count 记录精确抠除底色的图片数。文字气泡不计入位图放大统计。
