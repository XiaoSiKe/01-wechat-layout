"""Original cover drawings and layout choices for 零一公众号排版."""

import math
from pathlib import Path

# Name, best use, default accent on the reading surface
THEMES = {
    "orbit": ("星际原刊", "活动复盘 · 星空横幅与左对齐长文", "#b6d5ff"),
    "flare": ("赤焰开场", "发布与开幕 · 红黑流线与斜切标题", "#ff6247"),
    "tide": ("极光招募", "找队友 · 青蓝光场与右对齐题头", "#77f4e2"),
    "violet": ("紫夜清单", "岗位与议程 · 紫色光环与分项索引", "#edbaff"),
    "terrain": ("山脊线稿", "工程与作品 · 等高网面与中轴构图", "#eeeeee"),
    "beam": ("光隙邀请", "展览与短邀请 · 折光与对角留白", "#ffffff"),
    "folio": ("银盐画册", "人物与摄影 · 宋体刊头与黑白拼片", "#242424"),
    "cobalt": ("钴蓝图解", "产品与方法 · 轴测图与蓝色章节号", "#102fad"),
    "grove": ("林间来信", "随笔与书信 · 远山与纸色正文", "#355531"),
    "arch": ("建筑档案", "项目与空间 · 透视柱廊与边栏索引", "#764226"),
}

PICKS = {
    "review": ("orbit", "folio", "terrain"),
    "launch": ("flare", "beam", "cobalt"),
    "recruit": ("tide", "violet", "arch"),
    "essay": ("grove", "folio", "beam"),
    "tech": ("cobalt", "terrain", "arch"),
    "gallery": ("folio", "arch", "grove"),
}


def choose(manifest, override=None):
    names = override or manifest.get("themes")
    if names is None and "variants" in manifest:
        return None  # v1 comparison only changes accent
    if names is None:
        genre = manifest.get("genre", "review")
        if genre not in PICKS:
            raise ValueError(f"Unknown genre {genre}. Options: {', '.join(PICKS)}")
        return list(PICKS[genre])
    if names == "all":
        return list(THEMES)
    if isinstance(names, str):
        names = names.split(",")
    names = [s.strip() for s in names]
    if (
        not names
        or len(names) != len(set(names))
        or any(s not in THEMES for s in names)
    ):
        raise ValueError(f"Use unique themes from {', '.join(THEMES)} or all")
    return names


def terrain():
    def xyz(x, z):
        def mountain(mx, mz, sx, sz, height):
            return height * math.exp(-(((x - mx) / sx) ** 2) - ((z - mz) / sz) ** 2)

        y = (
            mountain(0.12, 0.39, 0.25, 0.36, 178)
            + mountain(0.7, 0.54, 0.24, 0.30, 244)
            + mountain(1, 0.2, 0.18, 0.4, 100)
            + 14 * math.sin(14 * x + 7 * z) * math.cos(z * 9)
        )
        return f"{375 + (x - 0.5) * (750 + 500 * z):.1f},{336 + 205 * z + 170 * z * z - y:.1f}"

    paths = []
    for j in range(50):
        line = " ".join(xyz(i / 100, j / 49) for i in range(101))
        paths.append(
            f'<polyline stroke-opacity="{0.20 + 0.013 * j:.2f}" points="{line}"/>'
        )
    for i in range(81):
        line = " ".join(xyz(i / 80, j / 60) for j in range(61))
        paths.append(f'<polyline stroke-opacity=".34" points="{line}"/>')
    return '<g fill="none" stroke="#eee" stroke-width=".94">' + "".join(paths) + "</g>"


def cobalt():
    parts = ['<g stroke="#243ac7" stroke-width=".8" opacity=".19">']
    for x in range(-900, 1200, 40):
        parts.append(f'<path d="M{x} 0l1080 540M{x} 0l-1080 540"/>')
    parts.append('</g><g transform="translate(378 170)">')
    for i in range(5):
        y = 265 - i * 66
        parts.append(
            f'<g transform="translate(0 {y})"><path fill="#0a1a78" d="M-220 0L0 110V126L-220 16Z"/>'
            '<path fill="#233ee4" d="M0 110L220 0V16L0 126Z"/>'
            f'<path stroke="#1631c7" fill="{["#1c33dc", "#617dff", "#bdcaff", "#f5f9ff", "#092cd4"][i]}" d="M0 -110L220 0L0 110L-220 0Z"/>'
        )
        if i == 4:
            for k in range(10, 169, 10):
                parts.append(
                    f'<ellipse rx="{k}" ry="{k / 2}" fill="none" stroke="white" stroke-width="1.4"/>'
                )
        parts.append("</g>")
    parts.append("</g>")
    for x, y in [(57, 140), (693, 140), (57, 445), (693, 445)]:
        parts.append(
            f'<path d="M{x - 11} {y}h22m-11 -11v22" stroke="#0e30c2" stroke-width="2"/>'
        )
    return "".join(parts)


def arch():
    parts = [
        '<rect width="750" height="660" fill="#e6ded3"/>',
        '<path d="M0 550L750 270V660H0Z" fill="#bda38d"/>',
        '<circle cx="551" cy="161" r="87" fill="#aa5e36"/>',
    ]
    for i in range(14, -1, -1):
        u = 0.81**i
        x, y = 655 - 704 * u, 351 * (1 - u)
        parts.append(
            f'<g transform="translate({x:.2f} {y:.2f}) scale({u:.4f})">'
            '<path d="M99 622V-5L155 24V602Z" fill="#503426"/>'
            '<path d="M0 -5H99V622L0 652Z" fill="#f7f3e9"/>'
            '<path d="M99 622L532 590L503 601L0 652Z" fill="#634430"/></g>'
        )
    return "".join(parts)


def grove():
    parts = [
        """<defs>
      <linearGradient id="sky" x2="0" y2="1"><stop stop-color="#b5bf90"/><stop offset=".44" stop-color="#faf1cd"/><stop offset=".99" stop-color="#b4c39c"/></linearGradient>
      <filter id="soft"><feGaussianBlur stdDeviation="6"/></filter></defs>
      <rect width="750" height="700" fill="url(#sky)"/>
      <circle cx="534" cy="218" r="63" fill="#fffde7"/>
      <g filter="url(#soft)">"""
    ]
    for i, color in enumerate(["#adb897", "#74896b", "#495f40", "#1e402e", "#122b20"]):
        points = " ".join(
            f"{x},{281 + i * 72 + 56 * math.sin(x / 194 + 2.5 * i) + 14 * math.sin(x / 64 + i) + 4 * math.cos(x / 11):.0f}"
            for x in range(-45, 810, 4)
        )
        parts.append(f'<polygon fill="{color}" points="-45,720 {points} 810,720"/>')
    parts.append("</g>")
    return "".join(parts)


def flare():
    return """<defs>
    <linearGradient id="fire" x1="0" y1="1" x2="0.65" y2="0">
    <stop stop-color="#210002"/><stop offset=".38" stop-color="#fa2300"/>
    <stop offset=".46" stop-color="#ff9771"/><stop offset=".49" stop-color="#ff1d00"/>
    <stop offset=".56" stop-color="#4e0000"/><stop offset=".78" stop-color="#ef1700"/>
    <stop offset="1" stop-color="#130000"/></linearGradient>
    <filter id="f"><feGaussianBlur stdDeviation="22"/></filter></defs>
    <path filter="url(#f)" stroke="#e20c00" stroke-width="72" fill="none"
    d="M-130 140Q458 -104 326 225T661 259T860 611"/>
    <path fill="url(#fire)" fill-rule="evenodd" d="M-40 161C425 -210 238 471 478 154S859 -9 784 290S89 419 212 674C-153 591 551 391 190 291Q-170 235 -40 161ZM526 202Q438 431 628 255T526 202Z"/>""" + "".join(
        f'<path d="M-40 {228 + i * 6}C230 {42 - i * 21} {403 - i * 12} 547 830 {225 - i * 8}" stroke="#ffb08e" opacity=".5" stroke-width=".9" fill="none"/>'
        for i in range(13)
    )


def violet():
    return """<defs><linearGradient id="metal" x1="0" y1=".2" x2=".45" y2="1">
    <stop stop-color="#291452"/><stop offset=".29" stop-color="#9853ed"/>
    <stop offset=".47" stop-color="#edb4ff"/><stop offset=".51" stop-color="#ffddfe"/>
    <stop offset=".64" stop-color="#5822af"/><stop offset=".94" stop-color="#0e041b"/>
    </linearGradient></defs>""" + "".join(
        f'<ellipse transform="rotate({-42 + i * 5} 381 311)" cx="381" cy="311" rx="323" ry="123" stroke="url(#metal)" stroke-width="16" fill="none"/>'
        for i in range(17)
    )


def art(theme):
    drawing = {
        "terrain": terrain,
        "cobalt": cobalt,
        "arch": arch,
        "grove": grove,
        "flare": flare,
        "violet": violet,
    }.get(theme)
    if not drawing:
        return '<div class="art" aria-hidden="true"></div>'
    return (
        '<div class="art" aria-hidden="true"><svg viewBox="0 0 750 660" width="100%" '
        'xmlns="http://www.w3.org/2000/svg">' + drawing() + "</svg></div>"
    )


def stylesheet(theme, image):
    css = (Path(__file__).parent / "themes.css").read_text(encoding="utf-8")
    if theme == "orbit":
        css = css.replace(
            "PLANET", image("@skill/assets/backgrounds/planet-clouds.png")
        )
    else:
        css = css.replace("PLANET", "")
    return css.replace(
        "CLOUDS",
        image("@skill/assets/backgrounds/horizontal-clouds.png")
        if theme == "folio"
        else "",
    )
