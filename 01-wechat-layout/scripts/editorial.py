"""Plain article import and non-destructive editorial prompts."""

import re

# Each finding locates an editorial decision. Never alter or score the source.
PATTERNS = [
    (
        "铺垫",
        r"在这个[^。\n]{0,25}时代|随着.{1,12}不断发展|众所周知|毋庸置疑",
        "删掉起手句，下一句能否直接开篇？",
    ),
    (
        "归因",
        r"大家一致|业内人士|专家表示|广受好评|纷纷表示|每一位.{0,8}都|所有人都",
        "能指到哪条记录？一条反馈只代表说话的人。",
    ),
    (
        "拔高",
        r"里程碑|意义非凡|圆满落幕|圆满成功|开启.{0,8}新篇章|成果斐然|收获满满|彰显了",
        "用可核实的变化，或一次具体取舍，替换评价。",
    ),
    (
        "抽象",
        r"赋能|抓手|全方位|颠覆性|深度融合|重塑未来|无限可能|生态闭环",
        "谁用什么做了什么？留下能看见的动作。",
    ),
    (
        "套式",
        r"不是[^。！？\n]{1,34}而是|不仅仅是.{1,25}更是|让我们一起期待",
        "两边有独立信息吗？试读一句直接的说法。",
    ),
    (
        "草稿残留",
        r"作为(一个)?(AI|语言模型)|以下是.{0,18}(文案|文章|版本)|希望这对你|待补充|待确认|\[姓名\]",
        "核对原始材料，删去编辑过程、占位符和聊天客套。",
    ),
    (
        "长定语",
        r"[^，。？！、\s]{42,}",
        "找出主语和动作，读到哪里需要换气？保留原有条件。",
    ),
]


def read_article(text):
    """Parse a small, documented subset. Preserve line breaks and literal text."""
    sections = [{"id": "opening", "blocks": []}]
    blocks = sections[0]["blocks"]
    lines = []

    def flush():
        if lines:
            blocks.append({"type": "body", "text": "\n".join(lines)})
            lines.clear()

    for line in text.splitlines():
        if not line.strip():
            flush()
        elif line.startswith(
            ("# ", "## ", "> ", "@latin ", "@label ", "@intro ", "@note ", "@caption ")
        ):
            flush()
            mark, value = line.split(" ", 1)
            if mark == "##":
                blocks = []
                sections.append({"id": f"section-{len(sections)}", "blocks": blocks})
            kind = {"#": "title", "##": "heading", ">": "pull"}.get(mark, mark[1:])
            blocks.append({"type": kind, "text": value})
        elif line == "@logo" or line == "@signoff":
            flush()
            blocks.append({"type": line[1:]})
        elif re.fullmatch(r"!\[([^\]]*)\]\((.+)\)", line):
            flush()
            alt, src = re.fullmatch(r"!\[([^\]]*)\]\((.+)\)", line).groups()
            if re.match(r"^(?:https?:|data:|file:|//)", src, re.IGNORECASE):
                raise ValueError("Use a local image file, not an image URL")
            blocks.append({"type": "image", "alt": alt, "src": src})
        else:
            lines.append(line)
    flush()
    titles = [b["text"] for s in sections for b in s["blocks"] if b["type"] == "title"]
    if (
        len(titles) != 1
        or not titles[0].strip()
        or not any(b["type"] == "title" for b in sections[0]["blocks"])
    ):
        raise ValueError(
            "Start with exactly one nonempty # title before any ## heading"
        )
    return {"title": titles[0], "sections": sections}


def review(manifest):
    findings = []
    for section in manifest["sections"]:
        for i, block in enumerate(section["blocks"], 1):
            if block["type"] in (
                "image",
                "logo",
                "signature",
                "signoff",
                "wechat_text",
                "latin",
            ):
                continue
            text = "".join(r["text"] for r in block.get("runs", [block]))
            for label, pattern, prompt in PATTERNS:
                match = re.search(pattern, text)
                if match:
                    findings.append(
                        {
                            "section": section["id"],
                            "block": i,
                            "issue": label,
                            "match": match[0],
                            "prompt": prompt,
                        }
                    )
    return findings
