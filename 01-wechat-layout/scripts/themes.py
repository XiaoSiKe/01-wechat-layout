"""Original cover drawings and layout choices for 零一公众号排版."""

import math
from pathlib import Path

# Name, best use, default accent on the reading surface
THEMES = {
    "orbit": ("星际原刊", "活动复盘 · 星体弧线与左排大字", "#b6d5ff"),
    "flare": ("赤焰开场", "发布与开幕 · 红绸剪影与斜体大字", "#ff6247"),
    "tide": ("极光招募", "找队友 · 逆光海浪与右排标题", "#77f4e2"),
    "violet": ("紫夜清单", "岗位与议程 · 紫晶扇面与分项索引", "#edbaff"),
    "terrain": ("山脊线稿", "工程与作品 · 等高网面与中轴构图", "#eeeeee"),
    "beam": ("光隙邀请", "展览与短邀请 · 折光与对角留白", "#ffffff"),
    "folio": ("银盐画册", "人物与摄影 · 黑白照片与宋体竖题", "#242424"),
    "cobalt": ("钴蓝图解", "产品与方法 · 轴测图与蓝色章节号", "#102fad"),
    "grove": ("林间来信", "随笔与书信 · 林荫与纸色正文", "#355531"),
    "arch": ("建筑档案", "项目与空间 · 柱廊摄影与边栏索引", "#764226"),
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
    """A succession of opaque relief profiles. Hidden lines stay below the horizon."""

    def y(x, depth):
        ridge = sum(
            h * math.exp(-(((x - mid) / spread) ** 2) - (((depth - z) / extent) ** 2))
            for mid, z, h, spread, extent in [
                (147, 0.26, 178, 156, 0.25),
                (534, 0.41, 302, 182, 0.26),
                (624, 0.69, 156, 219, 0.28),
                (11, 0.76, 137, 240, 0.31),
            ]
        )
        ripples = sum(
            11
            * math.sin(x / period + depth * speed + math.sin(x / 66 + 9 * depth))
            / (i + 1)
            for i, (period, speed) in enumerate(
                [(26, 7), (17, 11), (8, 24), (4, 14), (2, 43)]
            )
        )
        return 317 + depth * 400 - ridge + ripples * (1.25 - depth)

    layers = [
        """<defs>
      <radialGradient id="haze"><stop stop-color="#fff" stop-opacity=".22"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></radialGradient>
      <linearGradient id="lunar" x2="0.18" y2="1"><stop stop-color="#fffbec"/><stop offset="1" stop-color="#86888b"/></linearGradient>
      </defs><circle cx="465" cy="185" r="183" fill="url(#haze)"/>
      <circle cx="465" cy="185" r="84" fill="url(#lunar)"/>"""
    ]
    for index in range(80):
        z = index / 79
        curve = " ".join(f"{x},{y(x, z):.1f}" for x in range(-4, 759, 4))
        layers.append(
            f'<polygon points="-5,725 {curve} 759,725" stroke="#f4f3ef" stroke-width="1.13" stroke-opacity="{0.35 + 0.53 * math.sin(math.pi * z):.2f}" fill="#101215"/>'
        )
    return "".join(layers)


def cobalt():
    """An axonometric helix rendered as a precision pen plot."""
    parts = [
        """<defs>
       <pattern id="draft" width="40" height="40" patternUnits="userSpaceOnUse">
         <path d="M0 40V0H40" fill="none" stroke="#3159b6" stroke-opacity=".22"/>
       </pattern>
       <linearGradient id="edge"><stop stop-color="#092783"/><stop offset=".42" stop-color="#1652f2"/>
       <stop offset=".7" stop-color="#6c9bff"/><stop offset="1" stop-color="#1136bb"/></linearGradient>
       </defs><rect width="750" height="660" fill="url(#draft)"/>
       <g fill="none" stroke="#2544a3" stroke-dasharray="3 6" opacity=".68">
       <path d="M375 0V660M0 330H750"/><circle cx="375" cy="330" r="300"/></g>"""
    ]
    # A circular sheet twisted through a quarter turn.
    for i in range(92):
        t = i / 91
        x = 375 + 58 * math.sin(math.tau * t)
        y = 162 + 336 * t
        angle = 32 * math.sin(math.pi * (t - 0.5))
        parts.append(
            f'<ellipse cx="{x:.2f}" cy="{y:.2f}" rx="222" ry="77" transform="rotate({angle:.2f} {x:.2f} {y:.2f})" stroke="url(#edge)" fill="#f4f8ff" fill-opacity=".085" stroke-width="1.85"/>'
        )
    for x in (54, 696):
        for y in (54, 606):
            parts.append(
                f'<path d="M{x - 10} {y}h20m-10 -10v20" stroke="#1636a1" stroke-width="1.5"/>'
            )
    return "".join(parts)


def violet():
    """Folded translucent glass with an eccentric axis."""
    plates = [
        """<defs>
    <linearGradient id="prism" x1="0" y1="0" x2="1" y2=".4">
    <stop stop-color="#fae2ff"/><stop offset=".03" stop-color="#9a6eff"/><stop offset=".29" stop-color="#2e105a"/>
    <stop offset=".72" stop-color="#10051f"/><stop offset=".96" stop-color="#cc75ff"/><stop offset="1" stop-color="#fff6ff"/>
    </linearGradient>
    <linearGradient id="lip" x2=".25" y2="1"><stop stop-color="#e8ceff"/><stop offset=".42" stop-color="#35185c"/>
    <stop offset=".76" stop-color="#bb6aff"/><stop offset="1" stop-color="#fae2ff"/></linearGradient>
    </defs>"""
    ]
    for i in range(47):
        angle = -48 + 3.3 * i
        plates.append(
            f'<g transform="translate({235 + 5.6 * i:.1f} {401 - 3.1 * i:.1f}) rotate({angle:.1f})"><rect x="-144" y="-225" width="288" height="450" rx="13" fill="url(#prism)" fill-opacity=".57" stroke="url(#lip)" stroke-width="2.15"/></g>'
        )
    return "".join(plates)


def beam():
    return """<defs>
      <linearGradient id="wall" x1="0" x2="1" y1="0" y2=".35"><stop stop-color="#080808"/><stop offset=".48" stop-color="#242424"/><stop offset="1" stop-color="#070707"/></linearGradient>
      <linearGradient id="floor" x1=".23" x2=".8" y1="0" y2="1"><stop stop-color="#fff"/><stop offset=".5" stop-color="#9a9998"/><stop offset="1" stop-color="#151515"/></linearGradient>
      <linearGradient id="slit" x1="0" x2="1" y1="0" y2="0"><stop stop-color="#444"/><stop offset=".82" stop-color="#fff"/><stop offset="1" stop-color="#ddd"/></linearGradient>
      <filter id="bl"><feGaussianBlur stdDeviation="24"/></filter>
      <filter id="tooth"><feTurbulence type="fractalNoise" baseFrequency=".7" numOctaves="3" stitchTiles="stitch"/></filter>
    </defs>
    <path d="M0 0H750V660H0Z" fill="url(#wall)"/>
    <path d="M246 61V456L750 660H401L229 458Z" fill="#eee" opacity=".42" filter="url(#bl)"/>
    <path d="M0 534L245 441L750 477V660H0Z" fill="#121212"/>
    <path d="M176 104L269 43V442L176 467Z" fill="url(#slit)"/>
    <path d="M176 467L269 442L762 620V660H504Z" fill="url(#floor)"/>
    <path d="M0 0H176V467L0 534Z" fill="#0a0a0a"/>
    <path d="M269 43V442L750 477V0H340Z" fill="#141414"/>
    <path d="M176 104L269 43" stroke="#eee"/>
    <rect width="750" height="660" filter="url(#tooth)" opacity=".1"/>"""


def art(theme):
    drawing = {
        "terrain": terrain,
        "cobalt": cobalt,
        "violet": violet,
        "beam": beam,
    }.get(theme)
    if not drawing:
        return '<div class="art" aria-hidden="true"></div>'
    return (
        '<div class="art" aria-hidden="true"><svg viewBox="0 0 750 660" width="100%" '
        'xmlns="http://www.w3.org/2000/svg">' + drawing() + "</svg></div>"
    )


def stylesheet(theme, image, default_art=True):
    css = (Path(__file__).parent / "themes.css").read_text(encoding="utf-8")
    photos = {
        "orbit": "planet-clouds.png",
        "folio": "silver.jpg",
        "grove": "grove.jpg",
        "arch": "atrium.jpg",
        "flare": "silk.jpg",
        "tide": "wave.jpg",
    }
    if default_art and theme in photos:
        url = image("@skill/assets/backgrounds/" + photos[theme])
        css += f"main{{--art:url({url})}}"
    return css
