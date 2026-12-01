#!/usr/bin/env python3
"""記事用 OGP 画像 (1200x630) を Pillow で描く。tcardgen と preview.py の置き換え。

デザインの正本は Design キャンバス「takeokunn.blog OGP ブラッシュアップ」の Main.dc.html。
カードの土台・λ シール・アバターの丸抜き・タグの色は build_assets.py と共有している。

  - 上段: カテゴリのチップ + 日付
  - タイトル: 76px (2 行まで) → 60px (3 行まで) → 50px (3 行まで) と入る大きさを選ぶ。
    それでも入らなければ 50px の 3 行目を「…」で切る。改行は BudouX の文節単位。
  - 下段: タグのピル (カテゴリ名は除く、最大 3 つ、サイトのタグと同じ色) + アバターとサイト名

使い方 (Hugo サイトのルートで):
  python3 -I themes/hugo-take-theme/scripts/ogp/render.py \
      --fonts fonts/ogp --avatar static/icon.png --site-config hugo.toml \
      --out static/ogp content/posts
  python3 -I .../render.py --check content/posts           # 「…」で切られるタイトルを警告 (exit 0)
  python3 -I .../render.py --sample "タイトル" --date 2025.04.02 --section fleeting \
      --tags nextdns --out sample.png                     # 1 枚だけ描く
"""
import argparse
import datetime
import importlib.util
import os
import re
import sys
from concurrent.futures import ProcessPoolExecutor

from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))

# build_assets.py の部品を使う (-I でも読めるようにパスで読み込む)。__pycache__ は作らない。
sys.dont_write_bytecode = True
_spec = importlib.util.spec_from_file_location("ogp_build_assets", os.path.join(HERE, "build_assets.py"))
BA = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(BA)
W, H, C, CARD, s, rgb, font = BA.W, BA.H, BA.C, BA.CARD, BA.s, BA.rgb, BA.font

try:
    import budoux  # type: ignore

    _PARSER = budoux.load_default_japanese_parser()
except ImportError:  # BudouX が無ければ日本語は 1 文字ずつ (禁則は守る)
    _PARSER = None

PAD_X, PAD_TOP, PAD_BOTTOM = 60, 56, 52
LEFT = CARD[0] + PAD_X                     # 116
RIGHT = CARD[2] - PAD_X                    # 1072
TITLE_W = 956
TITLE_TOP = CARD[1] + PAD_TOP + 40 + 26    # チップ 40px + 間 26px = 178
AVATAR = 56
ROW_CY = CARD[3] - PAD_BOTTOM - AVATAR / 2  # 下段の中心 = 482

# (文字サイズ, 行の高さ, 最大行数): 上から順に入るものを選ぶ
TITLE_STEPS = [(76, 1.32, 2), (60, 1.42, 3), (50, 1.40, 3)]

SECTION_COLORS = {"fleeting": "cyan", "permanent": "purple", "diary": "yellow", "literature": "green", "poem": "pink"}

# 行頭に置かない / 行末に残さない文字 (preview.py と同じ)
NO_START = set("、。.,ぁぃぅぇぉっゃゅょァィゥェォッャュョ)}]>」』）｝】＞≫］・ー―-：；／/ゝ々！？!?…")
NO_END = set("({[<「『（｛【＜≪［")


# ---------------------------------------------------------------- front matter

def _scalar(v):
    v = v.strip()
    if len(v) >= 2 and v[0] == v[-1] and v[0] in "\"'":
        v = v[1:-1]
    return v


def _yaml_min(text):
    """title / date / categories / tags だけ読む最小の YAML 読み取り。"""
    out, key = {}, None
    for line in text.splitlines():
        m = re.match(r"^([A-Za-z_][\w-]*)\s*:\s*(.*)$", line)
        if m:
            key, val = m.group(1), m.group(2).strip()
            if val.startswith("["):
                out[key] = [_scalar(x) for x in val.strip("[]").split(",") if x.strip()]
            elif val == "":
                out[key] = []
            else:
                out[key] = _scalar(val)
            continue
        m = re.match(r"^\s+-\s+(.*)$", line)
        if m and key and isinstance(out.get(key), list):
            out[key].append(_scalar(m.group(1)))
    return out


def front_matter(path):
    txt = open(path, encoding="utf-8").read()
    m = re.match(r"^(\+\+\+|---)\s*\n(.*?)\n\1\s*(\n|$)", txt, re.S)
    if not m:
        return {}
    if m.group(1) == "+++":
        import tomllib
        return tomllib.loads(m.group(2))
    return _yaml_min(m.group(2))


def as_list(v):
    if v is None:
        return []
    return [str(x) for x in v] if isinstance(v, list) else [str(v)]


def fmt_date(v):
    if isinstance(v, (datetime.date, datetime.datetime)):
        return v.strftime("%Y.%m.%d")
    m = re.match(r"(\d{4})-(\d{2})-(\d{2})", str(v or ""))
    return f"{m.group(1)}.{m.group(2)}.{m.group(3)}" if m else ""


def out_name(path):
    name = os.path.splitext(os.path.basename(path))[0]
    if name == "index":
        name = os.path.basename(os.path.dirname(path))
    return name + ".png"


# ---------------------------------------------------------------- 改行

def phrases(text):
    if _PARSER is None:  # 日本語は 1 文字ずつ、欧文は単語ごと
        return re.findall(r"[0-9A-Za-z\u00C0-\u024F]+|\s+|.", text, re.S)
    out = []
    for p in _PARSER.parse(text):
        # BudouX は英単語の後ろの空白を次の文節に付けることがあるので、空白で更に区切る
        out.extend(x for x in re.split(r"(\s+)", p) if x)
    return out


def _split_long(word, f, max_w):
    """1 文節が 1 行に入らないときは文字単位に割る。"""
    return list(word) if f.getlength(word) > max_w else [word]


def wrap(text, f, max_w):
    units = []
    for p in phrases(text):
        units.extend(_split_long(p, f, max_w))
    lines, cur = [], ""
    for u in units:
        if cur and f.getlength((cur + u).rstrip()) > max_w and not u.isspace():
            # 禁則: 行頭に来てはいけない文字は前の行に送る (1 文字だけはみ出しを許す)
            if u[0] in NO_START and f.getlength((cur + u[0]).rstrip()) <= max_w * 1.04:
                cur, u = cur + u[0], u[1:]
            # 行末に開き括弧を残さない
            while cur and cur[-1] in NO_END:
                cur, u = cur[:-1], cur[-1] + u
            lines.append(cur.rstrip())
            cur = u.lstrip()
        else:
            cur += u
    if cur.strip():
        lines.append(cur.rstrip())
    return lines


def ellipsize(line, f, max_w):
    while line and f.getlength(line + "…") > max_w:
        line = line[:-1]
    return line.rstrip("、。・ ") + "…"


def layout_title(fonts, title):
    """(フォントサイズ, 行の高さ px, 行のリスト, 切ったか) を返す。サイズは 1 倍の px。"""
    for size, lh, max_lines in TITLE_STEPS:
        f = font(fonts, "ExtraBold", size)
        lines = wrap(title, f, s(TITLE_W))
        if len(lines) <= max_lines:
            return size, size * lh, lines, False
    size, lh, max_lines = TITLE_STEPS[-1]
    f = font(fonts, "ExtraBold", size)
    lines = wrap(title, f, s(TITLE_W))
    kept = lines[:max_lines]
    kept[-1] = ellipsize(kept[-1], f, s(TITLE_W))
    return size, size * lh, kept, True


# ---------------------------------------------------------------- 描画

def draw_card(opts, title, date, section, tags):
    fonts = opts["fonts"]
    im = BA.canvas()
    BA.hex_sticker(im, fonts)
    d = ImageDraw.Draw(im)

    # 上段: カテゴリのチップ + 日付
    y = CARD[1] + PAD_TOP
    x = LEFT
    if section:
        col = C[SECTION_COLORS.get(section, "pink")]
        fc = font(fonts, "Bold", 22)
        tw = d.textlength(section, font=fc) / s(1)
        w, h = 14 + 10 + 10 + tw + 18, 40
        d.rounded_rectangle([s(x), s(y), s(x + w), s(y + h)], s(h / 2), fill=rgb(C["bg"]))
        d.ellipse([s(x + 14), s(y + h / 2 - 5), s(x + 24), s(y + h / 2 + 5)], fill=rgb(col))
        d.text((s(x + 34), s(y + h / 2)), section, font=fc, fill=rgb(col), anchor="lm")
        x += w + 18
    if date:
        d.text((s(x), s(y + 20)), date, font=font(fonts, "Medium", 24), fill=rgb(C["muted"]), anchor="lm")

    # タイトル
    size, lh, lines, _ = layout_title(fonts, title)
    ft = font(fonts, "ExtraBold", size)
    for i, line in enumerate(lines):
        d.text((s(LEFT), s(TITLE_TOP + i * lh + lh / 2)), line, font=ft, fill=rgb(C["fg"]), anchor="lm")

    # 下段右: アバター + サイト名 (右揃え)
    fb = font(fonts, "ExtraBold", 30)
    parts = [(opts["name"], C["fg"]), (".", C["pink"]), ("blog", C["fg"])]
    bw = sum(d.textlength(t, font=fb) for t, _ in parts) / s(1)
    bx = RIGHT - bw
    for t, col in parts:
        d.text((s(bx), s(ROW_CY)), t, font=fb, fill=rgb(col), anchor="lm")
        bx += d.textlength(t, font=fb) / s(1)
    brand_left = RIGHT - bw - 14 - AVATAR
    if opts.get("avatar"):
        av = BA.round_avatar(opts["avatar"], AVATAR, ring=3, ring_color=C["purple"])
        im.alpha_composite(av, (s(brand_left), s(ROW_CY - AVATAR / 2)))

    # 下段左: タグのピル
    fp = font(fonts, "Bold", 22)
    x, h = LEFT, 46
    for t in tags:
        tw = d.textlength(t, font=fp) / s(1)
        w = 16 + 12 + 10 + tw + 20
        if x + w > brand_left - 24:
            break
        top = ROW_CY - h / 2
        d.rounded_rectangle([s(x), s(top), s(x + w), s(top + h)], s(h / 2), fill=rgb(C["bg"]),
                            outline=rgb(C["line"]), width=s(2))
        d.ellipse([s(x + 16), s(ROW_CY - 6), s(x + 28), s(ROW_CY + 6)], fill=rgb(BA.tag_color(t, opts["tag_colors"])))
        d.text((s(x + 38), s(ROW_CY)), t, font=fp, fill=rgb(C["fg"]), anchor="lm")
        x += w + 12

    return im.resize((W, H), Image.LANCZOS).convert("RGB")


def post_fields(path):
    fm = front_matter(path)
    title = str(fm.get("title", "")).strip()
    cats = as_list(fm.get("categories"))
    section = cats[0] if cats else ""
    if not section:  # content/posts/<section>/xxx.md
        parent = os.path.basename(os.path.dirname(path))
        section = parent if parent in SECTION_COLORS else ""
    skip = set(SECTION_COLORS) | {c.lower() for c in cats}
    tags = [t for t in as_list(fm.get("tags")) if t.lower() not in skip][:3]
    return title, fmt_date(fm.get("date")), section, tags


def render_file(job):
    path, opts = job
    title, date, section, tags = post_fields(path)
    if not title:
        return None
    dest = os.path.join(opts["out"], out_name(path))
    draw_card(opts, title, date, section, tags).save(dest, optimize=True)
    return dest


def collect(paths):
    files = []
    for p in paths:
        if os.path.isfile(p):
            files.append(p)
            continue
        for root, _, names in os.walk(p):
            files += [os.path.join(root, n) for n in names if n.endswith(".md") and n != "_index.md"]
    return sorted(files)


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("paths", nargs="*", help="記事の .md かディレクトリ")
    p.add_argument("--fonts", default="fonts/ogp")
    p.add_argument("--avatar", default="assets/icons/avatar.png")
    p.add_argument("--name", help="サイト名の前半 (既定: params.author.name)")
    p.add_argument("--site-config", help="hugo.toml (params.tagColors と params.author.name を読む)")
    p.add_argument("--out", default="static/ogp")
    p.add_argument("--check", action="store_true", help="描かずに「…」で切られるタイトルを警告する")
    p.add_argument("--sample", help="このタイトルで 1 枚だけ描く (--out はファイル名)")
    p.add_argument("--date", default="")
    p.add_argument("--section", default="")
    p.add_argument("--tags", nargs="*", default=[])
    p.add_argument("-j", "--jobs", type=int, default=os.cpu_count() or 1)
    a = p.parse_args()

    params = BA.load_params(a.site_config)
    opts = dict(fonts=a.fonts, avatar=a.avatar if os.path.exists(a.avatar) else None,
                tag_colors=BA.load_tag_colors(params),
                name=a.name or params.get("author", {}).get("name") or "Author", out=a.out)
    if _PARSER is None:
        print("warning: budoux が無いので日本語は 1 文字単位で改行します", file=sys.stderr)

    if a.sample:
        draw_card(opts, a.sample, a.date, a.section, a.tags).save(a.out, optimize=True)
        print("wrote", a.out)
        return

    files = collect(a.paths)
    if a.check:
        cut = 0
        for path in files:
            title = post_fields(path)[0]
            if title and layout_title(a.fonts, title)[3]:
                cut += 1
                print(f"::warning file={path}::OGP のタイトルが 3 行に入らず「…」で切られます: {title}")
        print(f"checked {len(files)} files, {cut} truncated")
        return

    os.makedirs(a.out, exist_ok=True)
    with ProcessPoolExecutor(max_workers=a.jobs) as ex:
        done = [r for r in ex.map(render_file, [(f, opts) for f in files]) if r]
    print(f"wrote {len(done)} images to {a.out}")


if __name__ == "__main__":
    main()
