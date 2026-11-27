#!/usr/bin/env python3
"""Compose the 27 November 2026 front page (1024x1024) from six photos.

Run once in this session:  python3 compose.py
Reads photos/*.jpg, writes entry.png next to this script.
Layout is a newspaper front page of my own design: masthead, one hero
story, two mid stories, three bottom stories, footer.
"""
import os
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
W = H = 1024
PAPER = (248, 244, 234)
INK = (20, 20, 20)
RED = (166, 27, 27)
GREY = (90, 86, 78)
RULE = (20, 20, 20)

FONT_DIR = "/usr/share/fonts/truetype/noto"
SERIF_BLACK = os.path.join(FONT_DIR, "NotoSerifDisplay-Black.ttf")
SERIF = os.path.join(FONT_DIR, "NotoSerif-Bold.ttf")
SANS = os.path.join(FONT_DIR, "NotoSans-Bold.ttf")
SANS_REG = os.path.join(FONT_DIR, "NotoSans-Regular.ttf")


def font(path, size):
    return ImageFont.truetype(path, size)


def wrap(draw, fnt, text, max_w):
    """Greedy word wrap by measured width; returns a list of lines."""
    lines, cur = [], ""
    for word in text.split():
        trial = word if not cur else cur + " " + word
        if draw.textlength(trial, font=fnt) <= max_w:
            cur = trial
        else:
            if cur:
                lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines


def fit_lines(draw, path, start_size, text, max_w, max_lines, min_size=12):
    """Largest font size (<= start) whose wrap fits in max_lines."""
    size = start_size
    while size > min_size:
        fnt = font(path, size)
        if len(wrap(draw, fnt, text, max_w)) <= max_lines:
            return fnt, wrap(draw, fnt, text, max_w)
        size -= 1
    fnt = font(path, size)
    return fnt, wrap(draw, fnt, text, max_w)


def cover(im, tw, th):
    """Resize + centre-crop so the image exactly fills tw x th."""
    iw, ih = im.size
    scale = max(tw / iw, th / ih)
    nw, nh = max(1, round(iw * scale)), max(1, round(ih * scale))
    im = im.resize((nw, nh), Image.LANCZOS)
    x = (nw - tw) // 2
    y = (nh - th) // 2
    return im.crop((x, y, x + tw, y + th))


def draw_story(page, draw, x, y, w, photo, photo_h, kicker,
               headline, sub, head_size, sub_size, head_lines=2):
    """One story block: kicker, photo, headline, sub-headline.
    Returns the y just below the block."""
    kf = font(SANS, 15 if w < 340 else 17)
    draw.text((x, y), kicker, font=kf, fill=RED)
    y += kf.size + 8
    im = Image.open(os.path.join(HERE, "photos", photo)).convert("RGB")
    page.paste(cover(im, w, photo_h), (x, y))
    draw.rectangle([x, y, x + w - 1, y + photo_h - 1], outline=(0, 0, 0), width=1)
    y += photo_h + 10
    hf, hlines = fit_lines(draw, SERIF_BLACK, head_size, headline, w, head_lines)
    for line in hlines:
        draw.text((x, y), line, font=hf, fill=INK)
        y += hf.size + 4
    y += 2
    sf = font(SANS_REG, sub_size)
    for line in wrap(draw, sf, sub, w):
        draw.text((x, y), line, font=sf, fill=GREY)
        y += sf.size + 5
    return y


def main():
    page = Image.new("RGB", (W, H), PAPER)
    draw = ImageDraw.Draw(page)
    mx = 28                      # side margin
    cw = W - 2 * mx              # content width: 968

    # ---- Masthead -------------------------------------------------
    draw.rectangle([mx, 14, W - mx, 17], fill=RULE)
    title = "THE WORLD IN ONE DAY"
    tf = font(SERIF_BLACK, 58)
    tw = draw.textlength(title, font=tf)
    draw.text(((W - tw) / 2, 26), title, font=tf, fill=INK)
    draw.rectangle([mx, 100, W - mx, 101], fill=RULE)
    date = "FRIDAY, 27 NOVEMBER 2026"
    df = font(SANS, 20)
    dw = draw.textlength(date, font=df)
    draw.text(((W - dw) / 2, 108), date, font=df, fill=INK)
    draw.rectangle([mx, 140, W - mx, 143], fill=RULE)

    # ---- Hero story: the prisoner swap ----------------------------
    y = 154
    kf = font(SANS, 18)
    draw.text((mx, y), "RUSSIA  \u2013  UKRAINE", font=kf, fill=RED)
    y += kf.size + 8
    im = Image.open(os.path.join(HERE, "photos", "swap.jpg")).convert("RGB")
    page.paste(cover(im, cw, 172), (mx, y))
    draw.rectangle([mx, y, mx + cw - 1, y + 171], outline=(0, 0, 0), width=1)
    y += 172 + 10
    hero_head = "THE BIGGEST SWAP OF THE WAR IS COMING"
    hf, hlines = fit_lines(draw, SERIF_BLACK, 38, hero_head, cw, 1)
    for line in hlines:
        draw.text((mx, y), line, font=hf, fill=INK)
        y += hf.size + 4
    y += 2
    hero_sub = ("US envoys say the largest prisoner exchange of the war will happen "
                "\u201cshortly\u201d before the holidays \u2014 as Trump presses Putin in "
                "China to pull Russia\u2019s forces back from Europe.")
    sf = font(SANS_REG, 18)
    for line in wrap(draw, sf, hero_sub, cw):
        draw.text((mx, y), line, font=sf, fill=GREY)
        y += sf.size + 5

    # ---- Divider (placed below the hero text, not at a fixed y) -----
    y += 8
    draw.rectangle([mx, y, W - mx, y + 1], fill=RULE)
    y += 12

    # ---- Middle row: Gaza + Kuwait --------------------------------
    gap = 24
    col2 = (cw - gap) // 2
    end_a = draw_story(page, draw, mx, y, col2, "gaza.jpg", 148,
               "GAZA",
               "A MILLION AT RISK AS GAZA BRACES",
               "Katz warns of an operation that could displace a million "
               "Palestinians; three die in a drone strike.",
               26, 16)
    end_b = draw_story(page, draw, mx + col2 + gap, y, col2, "kuwait.jpg", 148,
               "IRAN \u2013 KUWAIT",
               "DRONES OVER THE GULF",
               "An Iranian strike on a vital Kuwaiti site injures four; "
               "flights are diverted as Kuwait intercepts the drones.",
               26, 16)
    y = max(end_a, end_b) + 8
    draw.rectangle([mx, y, W - mx, y + 1], fill=RULE)
    y += 12

    # ---- Bottom row: Bangkok, Pyongyang, Markets ------------------
    gap3 = 20
    col3 = (cw - 2 * gap3) // 3
    stories = [
        ("refinery.jpg", "BANGKOK",
         "REFINERY FIRE INJURES SEVEN",
         "Fire at the Bangchak refinery leaves four seriously hurt; "
         "every unit is shut down."),
        ("pyongyang.jpg", "NORTH KOREA",
         "KIM VOWS MORE NUCLEAR WEAPONS",
         "Kim brushes off Trump\u2019s offer, orders a bigger arsenal "
         "\u2014 and halts aid to Russia."),
        ("markets.jpg", "MARKETS",
         "TARIFF SHOCK SINKS WORLD STOCKS",
         "Shares fall around the globe as Trump\u2019s tariffs rattle "
         "investors."),
    ]
    ends = []
    for i, (photo, kicker, head, sub) in enumerate(stories):
        ends.append(draw_story(page, draw, mx + i * (col3 + gap3), y, col3,
                   photo, 88, kicker, head, sub, 19, 14))
    y = max(ends)
    print("bottom ends at y =", y)

    # ---- Footer ---------------------------------------------------
    y += 8
    draw.rectangle([mx, y, W - mx, y + 1], fill=RULE)
    foot = "27 NOVEMBER 2026  \u2022  SIX STORIES FROM AROUND THE WORLD"
    ff = font(SANS, 15)
    fw = draw.textlength(foot, font=ff)
    draw.text(((W - fw) / 2, y + 7), foot, font=ff, fill=INK)

    out = os.path.join(HERE, "entry.png")
    page.save(out, "PNG", optimize=True)
    size = os.path.getsize(out)
    print("entry.png:", page.size, size, "bytes")
    if size > 1048576:
        # PNG too big: store the same pixels as JPEG bytes (name stays
        # entry.png; the format is told apart by its first bytes).
        page.save(out, "JPEG", quality=88, optimize=True)
        print("re-saved as JPEG bytes:", os.path.getsize(out), "bytes")


if __name__ == "__main__":
    main()
