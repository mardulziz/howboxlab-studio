"""Composite HOWBOXLAB YouTube Channel Branding Kit (3 Avatar Options, 3 Banner Options, Pilot #1 Shorts Cover).

Inputs:  channel-kit/raw_3d/*.png (rendered directly from Blender 5.0.1 kit)
Outputs: channel-kit/final/*.png  (upload-ready PNGs + visual comparison sheets)
"""
import math
import os
from PIL import Image, ImageDraw, ImageFilter, ImageFont

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
RAW_DIR = os.path.join(BASE_DIR, "raw_3d")
OUT_DIR = os.path.join(BASE_DIR, "final")
os.makedirs(OUT_DIR, exist_ok=True)


def load_font(size, bold=True):
    win_fonts = os.path.join(os.environ.get("WINDIR", r"C:\Windows"), "Fonts")
    candidates = (
        [
            # macOS
            "/System/Library/Fonts/Supplemental/Arial Black.ttf",
            "/System/Library/Fonts/HelveticaNeue.ttc",
            "/System/Library/Fonts/Avenir Next.ttc",
            "/System/Library/Fonts/Supplemental/DIN Alternate Bold.ttf",
            "/System/Library/Fonts/SFNS.ttf",
            # Windows
            os.path.join(win_fonts, "ariblk.ttf"),
            os.path.join(win_fonts, "segoeuib.ttf"),
            os.path.join(win_fonts, "arialbd.ttf"),
            # Linux
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        ]
        if bold
        else [
            # macOS
            "/System/Library/Fonts/Avenir Next.ttc",
            "/System/Library/Fonts/HelveticaNeue.ttc",
            "/System/Library/Fonts/Supplemental/Arial.ttf",
            # Windows
            os.path.join(win_fonts, "segoeui.ttf"),
            os.path.join(win_fonts, "arial.ttf"),
            # Linux
            "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        ]
    )
    for path in candidates:
        if os.path.exists(path):
            try:
                # For HelveticaNeue.ttc index 10 is CondensedBlack / 1 is Bold; Avenir Next index 0/7
                if path.endswith("Avenir Next.ttc"):
                    return ImageFont.truetype(path, size, index=7 if bold else 0)
                if path.endswith("HelveticaNeue.ttc"):
                    return ImageFont.truetype(path, size, index=1 if bold else 0)
                return ImageFont.truetype(path, size)
            except Exception:
                try:
                    return ImageFont.truetype(path, size)
                except Exception:
                    continue
    return ImageFont.load_default()


def hex_rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def radial_bg(w, h, inner_hex, outer_hex, center=(0.5, 0.5)):
    """Fast smooth radial gradient using low-res generation + bicubic upscale."""
    sw, sh = max(120, w // 8), max(120, h // 8)
    img = Image.new("RGB", (sw, sh))
    px = img.load()
    c0, c1 = hex_rgb(inner_hex), hex_rgb(outer_hex)
    cx, cy = sw * center[0], sh * center[1]
    max_d = math.hypot(max(cx, sw - cx), max(cy, sh - cy))
    for y in range(sh):
        for x in range(sw):
            k = min(1.0, math.hypot(x - cx, y - cy) / max_d)
            k = k * k * (3 - 2 * k)
            px[x, y] = tuple(int(c0[i] + (c1[i] - c0[i]) * k) for i in range(3))
    return img.resize((w, h), Image.Resampling.BICUBIC).convert("RGBA")


def trim_alpha(img, pad=10):
    bbox = img.getbbox()
    if not bbox:
        return img
    x0, y0, x1, y1 = bbox
    x0 = max(0, x0 - pad)
    y0 = max(0, y0 - pad)
    x1 = min(img.width, x1 + pad)
    y1 = min(img.height, y1 + pad)
    return img.crop((x0, y0, x1, y1))


def paste_with_shadow(canvas, fg, xy, shadow_offset=(0, 14), shadow_blur=24, shadow_alpha=70):
    alpha = fg.split()[-1]
    shadow = Image.new("RGBA", fg.size, (20, 24, 16, 0))
    sh_mask = alpha.point(lambda p: int(p * shadow_alpha / 255))
    shadow.putalpha(sh_mask)
    shadow = shadow.filter(ImageFilter.GaussianBlur(shadow_blur))
    canvas.alpha_composite(shadow, (xy[0] + shadow_offset[0], xy[1] + shadow_offset[1]))
    canvas.alpha_composite(fg, xy)


def fit_box(img, max_w, max_h):
    ratio = min(max_w / img.width, max_h / img.height)
    nw, nh = max(1, int(img.width * ratio)), max(1, int(img.height * ratio))
    return img.resize((nw, nh), Image.Resampling.LANCZOS)


def draw_blueprint_grid(img, spacing=48, color=(85, 107, 69, 26), major_every=4, major_color=(85, 107, 69, 48)):
    overlay = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(overlay)
    w, h = img.size
    for idx, x in enumerate(range(0, w, spacing)):
        c = major_color if idx % major_every == 0 else color
        d.line([(x, 0), (x, h)], fill=c, width=1)
    for idx, y in enumerate(range(0, h, spacing)):
        c = major_color if idx % major_every == 0 else color
        d.line([(0, y), (w, y)], fill=c, width=1)
    img.alpha_composite(overlay)


def draw_brand_lockup(canvas, cx, cy, dark_mode=False, scale=1.0, show_handle=True):
    """Draw crisp HOWBOXLAB studio wordmark + tagline centered at (cx, cy)."""
    d = ImageDraw.Draw(canvas)
    font_title = load_font(int(116 * scale), bold=True)
    font_sub = load_font(int(34 * scale), bold=True)
    font_handle = load_font(int(26 * scale), bold=False)

    title_col = (245, 240, 230, 255) if dark_mode else (38, 46, 33, 255)
    accent_mustard = (229, 170, 43, 255)
    accent_olive = (85, 107, 69, 255)
    sub_col = (232, 224, 210, 235) if dark_mode else (75, 88, 66, 255)

    # Measure "HOW" + "BOX" + "LAB" with subtle color rhythm
    parts = [
        ("HOW", title_col),
        ("BOX", accent_mustard if dark_mode else accent_olive),
        ("LAB", title_col),
    ]
    widths = [d.textbbox((0, 0), t, font=font_title)[2] for t, _ in parts]
    total_w = sum(widths)
    x = cx - total_w // 2
    y_title = cy - int(86 * scale)

    # Subtle shadow for depth
    for (t, _), w_part in zip(parts, widths):
        sh_col = (10, 14, 8, 95) if dark_mode else (140, 130, 112, 45)
        d.text((x + 3, y_title + 4), t, font=font_title, fill=sh_col)
        x += w_part

    x = cx - total_w // 2
    for (t, col), w_part in zip(parts, widths):
        d.text((x, y_title), t, font=font_title, fill=col)
        x += w_part

    # Accent underline pill bar (clean gap below text baseline)
    tb_title = d.textbbox((0, y_title), "HOWBOXLAB", font=font_title)
    bar_w = int(140 * scale)
    bar_h = int(9 * scale)
    bar_y = tb_title[3] + int(20 * scale)
    d.rounded_rectangle(
        [cx - bar_w // 2, bar_y, cx + bar_w // 2, bar_y + bar_h],
        radius=bar_h // 2,
        fill=accent_mustard,
    )

    # Tagline
    tag = "HOW EVERYDAY THINGS ACTUALLY WORK"
    tb = d.textbbox((0, 0), tag, font=font_sub)
    tw = tb[2] - tb[0]
    y_tag = bar_y + bar_h + int(18 * scale)
    d.text((cx - tw // 2, y_tag), tag, font=font_sub, fill=sub_col)

    if show_handle:
        handle = "@howboxlab  •  3D ENGINEERING EXPLAINERS"
        hb = d.textbbox((0, 0), handle, font=font_handle)
        hw = hb[2] - hb[0]
        h_col = (229, 170, 43, 225) if dark_mode else (122, 75, 42, 225)
        d.text((cx - hw // 2, y_tag + int(46 * scale)), handle, font=font_handle, fill=h_col)


def build_avatars(mascot_bust, mascot_peek):
    size = 800
    outputs = {}

    # Option A: Warm Cream + Olive Ring + Mascot Bust
    av_a = radial_bg(size, size, "#F8F4EC", "#E7DEC9", (0.5, 0.44))
    d = ImageDraw.Draw(av_a)
    d.ellipse([26, 26, size - 26, size - 26], outline=(85, 107, 69, 255), width=22)
    d.ellipse([54, 54, size - 54, size - 54], outline=(229, 170, 43, 210), width=6)
    mb = fit_box(mascot_bust, 710, 710)
    paste_with_shadow(av_a, mb, ((size - mb.width) // 2 + 12, size - mb.height + 24), (0, 12), 20, 55)
    p_a = os.path.join(OUT_DIR, "avatar_A_cream_ring.png")
    av_a.convert("RGB").save(p_a, "PNG")
    outputs["A"] = (av_a, p_a, "Opsi A: Warm Cream + Ring Olive")

    # Option B: Dark Olive High-Contrast + Mustard Ring + Mascot Bust
    av_b = radial_bg(size, size, "#4D633E", "#2C3A23", (0.5, 0.42))
    d = ImageDraw.Draw(av_b)
    d.ellipse([26, 26, size - 26, size - 26], outline=(229, 170, 43, 255), width=20)
    d.ellipse([54, 54, size - 54, size - 54], outline=(239, 234, 225, 110), width=5)
    paste_with_shadow(av_b, mb, ((size - mb.width) // 2 + 12, size - mb.height + 24), (0, 14), 24, 110)
    p_b = os.path.join(OUT_DIR, "avatar_B_dark_olive.png")
    av_b.convert("RGB").save(p_b, "PNG")
    outputs["B"] = (av_b, p_b, "Opsi B: Dark Olive High-Contrast")

    # Option C: Mascot Peeking Out of Box on Warm Cream
    av_c = radial_bg(size, size, "#F8F4EC", "#E5DACA", (0.5, 0.45))
    d = ImageDraw.Draw(av_c)
    d.ellipse([26, 26, size - 26, size - 26], outline=(122, 75, 42, 235), width=20)
    mp = fit_box(mascot_peek, 690, 690)
    paste_with_shadow(av_c, mp, ((size - mp.width) // 2, (size - mp.height) // 2 + 16), (0, 16), 24, 65)
    p_c = os.path.join(OUT_DIR, "avatar_C_box_peek.png")
    av_c.convert("RGB").save(p_c, "PNG")
    outputs["C"] = (av_c, p_c, "Opsi C: Mascot Ngintip dari Box")

    # Comparison Preview Sheet (showing circular crop + tiny 72px Shorts feed size)
    sheet = Image.new("RGB", (1500, 660), (24, 26, 24))
    ds = ImageDraw.Draw(sheet)
    f_hdr = load_font(30, bold=True)
    f_lbl = load_font(22, bold=True)
    f_sm = load_font(18, bold=False)

    ds.text((40, 24), "HOWBOXLAB — Profile Picture Options (YouTube Circle + Tiny 72px Shorts Icon Test)", font=f_hdr, fill=(245, 240, 230))

    mask_lg = Image.new("L", (380, 380), 0)
    ImageDraw.Draw(mask_lg).ellipse([0, 0, 380, 380], fill=255)
    mask_sm = Image.new("L", (76, 76), 0)
    ImageDraw.Draw(mask_sm).ellipse([0, 0, 76, 76], fill=255)

    for i, key in enumerate(("A", "B", "C")):
        img_rgba, _, label = outputs[key]
        cx = 250 + i * 500
        lg = img_rgba.convert("RGB").resize((380, 380), Image.Resampling.LANCZOS)
        sheet.paste(lg, (cx - 190, 88), mask_lg)

        # Tiny icon simulation
        sm = img_rgba.convert("RGB").resize((76, 76), Image.Resampling.LANCZOS)
        sheet.paste(sm, (cx - 38, 496), mask_sm)
        ds.text((cx + 50, 522), "72px feed", font=f_sm, fill=(180, 180, 175))

        lb = ds.textbbox((0, 0), label, font=f_lbl)
        ds.text((cx - (lb[2] - lb[0]) // 2, 594), label, font=f_lbl, fill=(229, 170, 43))

    prev_path = os.path.join(OUT_DIR, "preview_avatars_all3.png")
    sheet.save(prev_path, "PNG")
    return prev_path


def build_banners(mascot_bust, diorama_hero):
    W, H = 2560, 1440
    # YouTube safe area centered: 1546 x 423 -> x: [507, 2053], y: [508, 932]
    SAFE_X0, SAFE_Y0, SAFE_X1, SAFE_Y1 = 507, 508, 2053, 932
    CY = H // 2

    outputs = {}

    # --------------------------------------------------------------
    # Option A: Studio Blueprint Lab (Warm Cream #EFEAE1 + Grid)
    # --------------------------------------------------------------
    bn_a = radial_bg(W, H, "#F7F3EB", "#E3DAC8", (0.5, 0.5))
    draw_blueprint_grid(bn_a, spacing=52, color=(85, 107, 69, 22), major_every=4, major_color=(85, 107, 69, 44))

    # Subtle olive top/bottom architectural bands outside safe area (for TV/Desktop polish)
    da = ImageDraw.Draw(bn_a)
    da.rectangle([0, 0, W, 38], fill=(85, 107, 69, 255))
    da.rectangle([0, H - 38, W, H], fill=(85, 107, 69, 255))

    # Left inside safe area: Mascot Bust
    m_left = fit_box(mascot_bust, 360, 390)
    paste_with_shadow(bn_a, m_left, (SAFE_X0 + 18, SAFE_Y1 - m_left.height + 16), (0, 12), 20, 55)

    # Right inside safe area: Hero Cutaway Diorama
    d_right = fit_box(diorama_hero, 430, 395)
    paste_with_shadow(bn_a, d_right, (SAFE_X1 - d_right.width - 10, CY - d_right.height // 2), (0, 14), 22, 65)

    # Center typography
    draw_brand_lockup(bn_a, W // 2 - 12, CY + 6, dark_mode=False, scale=0.84, show_handle=True)

    p_a = os.path.join(OUT_DIR, "banner_A_studio_blueprint.png")
    bn_a.convert("RGB").save(p_a, "PNG")
    outputs["A"] = (bn_a, p_a, "Opsi A: Studio Blueprint Lab (Terang)")

    # --------------------------------------------------------------
    # Option B: Dark Olive Lab (#2A3622 + Warm Glow)
    # --------------------------------------------------------------
    bn_b = radial_bg(W, H, "#3A4B30", "#1E2818", (0.5, 0.5))
    draw_blueprint_grid(bn_b, spacing=52, color=(239, 234, 225, 14), major_every=4, major_color=(229, 170, 43, 28))
    db = ImageDraw.Draw(bn_b)
    db.rectangle([0, 0, W, 32], fill=(229, 170, 43, 255))
    db.rectangle([0, H - 32, W, H], fill=(229, 170, 43, 255))

    paste_with_shadow(bn_b, m_left, (SAFE_X0 + 18, SAFE_Y1 - m_left.height + 16), (0, 14), 24, 120)
    paste_with_shadow(bn_b, d_right, (SAFE_X1 - d_right.width - 10, CY - d_right.height // 2), (0, 16), 26, 130)
    draw_brand_lockup(bn_b, W // 2 - 12, CY + 6, dark_mode=True, scale=0.84, show_handle=True)

    p_b = os.path.join(OUT_DIR, "banner_B_dark_olive.png")
    bn_b.convert("RGB").save(p_b, "PNG")
    outputs["B"] = (bn_b, p_b, "Opsi B: Dark Olive Lab (Gelap Elegan)")

    # --------------------------------------------------------------
    # Option C: Super Minimalist Editorial (Clean #EFEAE1 + 1 Prop)
    # --------------------------------------------------------------
    bn_c = radial_bg(W, H, "#FAF7F1", "#EAE2D3", (0.5, 0.5))
    d_min = fit_box(diorama_hero, 470, 405)
    paste_with_shadow(bn_c, d_min, (SAFE_X1 - d_min.width - 30, CY - d_min.height // 2), (0, 16), 24, 55)
    draw_brand_lockup(bn_c, W // 2 - 220, CY + 6, dark_mode=False, scale=0.90, show_handle=True)

    p_c = os.path.join(OUT_DIR, "banner_C_minimalist.png")
    bn_c.convert("RGB").save(p_c, "PNG")
    outputs["C"] = (bn_c, p_c, "Opsi C: Super Minimalist Editorial")

    # Stacked Preview Sheet (showing safe-area guide clearly)
    pw, ph = 1280, 720
    sheet = Image.new("RGB", (pw + 80, (ph + 90) * 3 + 80), (22, 24, 22))
    ds = ImageDraw.Draw(sheet)
    f_hdr = load_font(23, bold=True)
    f_lbl = load_font(24, bold=True)
    ds.text((40, 24), "HOWBOXLAB — YouTube Banner Options (2560x1440 • Kuning = Safe Area HP & Desktop)", font=f_hdr, fill=(245, 240, 230))

    sx0, sy0, sx1, sy1 = SAFE_X0 // 2, SAFE_Y0 // 2, SAFE_X1 // 2, SAFE_Y1 // 2
    for idx, key in enumerate(("A", "B", "C")):
        img_rgba, _, label = outputs[key]
        y_off = 80 + idx * (ph + 90)
        ds.text((40, y_off), label, font=f_lbl, fill=(229, 170, 43))
        thumb = img_rgba.convert("RGB").resize((pw, ph), Image.Resampling.LANCZOS)
        dt = ImageDraw.Draw(thumb)
        dt.rectangle([sx0, sy0, sx1, sy1], outline=(255, 210, 60), width=3)
        sheet.paste(thumb, (40, y_off + 36))

    prev_path = os.path.join(OUT_DIR, "preview_banners_all3.png")
    sheet.save(prev_path, "PNG")
    return prev_path


def build_shorts_cover(shorts_alpha):
    W, H = 1080, 1920
    bg = radial_bg(W, H, "#F8F4EC", "#E5DCCB", (0.5, 0.48))
    # Subtle contact shadow ellipse under the diorama
    sh = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(sh).ellipse([140, 1280, 940, 1460], fill=(48, 38, 28, 52))
    sh = sh.filter(ImageFilter.GaussianBlur(42))
    bg.alpha_composite(sh)

    # Center trimmed diorama hero cleanly so both 9:16 and 1:1 center-crop look balanced
    fg = fit_box(shorts_alpha, 1020, 1340)
    bg.alpha_composite(fg, ((W - fg.width) // 2, (H - fg.height) // 2 + 20))

    out_path = os.path.join(OUT_DIR, "shorts_cover_pilot1.png")
    bg.convert("RGB").save(out_path, "PNG")
    return out_path


def main():
    mascot_bust = trim_alpha(Image.open(os.path.join(RAW_DIR, "mascot_bust_alpha.png")).convert("RGBA"), pad=8)
    mascot_peek = trim_alpha(Image.open(os.path.join(RAW_DIR, "mascot_peek_box_alpha.png")).convert("RGBA"), pad=8)
    diorama_hero = trim_alpha(Image.open(os.path.join(RAW_DIR, "diorama_hero_alpha.png")).convert("RGBA"), pad=8)
    shorts_alpha = trim_alpha(Image.open(os.path.join(RAW_DIR, "shorts_cover_alpha.png")).convert("RGBA"), pad=8)

    p_av = build_avatars(mascot_bust, mascot_peek)
    p_bn = build_banners(mascot_bust, diorama_hero)
    p_sh = build_shorts_cover(shorts_alpha)
    print("Generated:")
    print(" -", p_av)
    print(" -", p_bn)
    print(" -", p_sh)


if __name__ == "__main__":
    main()
