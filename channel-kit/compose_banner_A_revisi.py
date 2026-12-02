"""Composite Banner Opsi A revisions (A1: Evergreen Engineering Cutaway Box, A2: Clean Mascot + Typography)."""
import os
import sys
from PIL import Image, ImageDraw

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

import compose_channel_art as cca

RAW_DIR = os.path.join(BASE_DIR, "raw_3d")
OUT_DIR = os.path.join(BASE_DIR, "final")
ARTIFACT_DIR = os.environ.get("ARTIFACT_DIR", "")


def main():
    W, H = 2560, 1440
    SAFE_X0, SAFE_Y0, SAFE_X1, SAFE_Y1 = 507, 508, 2053, 932
    CY = H // 2

    mascot_bust = cca.trim_alpha(Image.open(os.path.join(RAW_DIR, "mascot_bust_alpha.png")).convert("RGBA"), pad=8)
    lab_box = cca.trim_alpha(Image.open(os.path.join(RAW_DIR, "evergreen_lab_box_alpha.png")).convert("RGBA"), pad=8)

    def make_studio_base():
        bg = cca.radial_bg(W, H, "#F7F3EB", "#E3DAC8", (0.5, 0.5))
        cca.draw_blueprint_grid(bg, spacing=52, color=(85, 107, 69, 22), major_every=4, major_color=(85, 107, 69, 44))
        d = ImageDraw.Draw(bg)
        d.rectangle([0, 0, W, 38], fill=(85, 107, 69, 255))
        d.rectangle([0, H - 38, W, H], fill=(85, 107, 69, 255))
        return bg

    # A1: Mascot Left + Centered HOWBOXLAB + Evergreen Cutaway Lab Box Right
    bn_a1 = make_studio_base()
    m_left = cca.fit_box(mascot_bust, 360, 390)
    cca.paste_with_shadow(bn_a1, m_left, (SAFE_X0 + 18, SAFE_Y1 - m_left.height + 16), (0, 12), 20, 55)
    b_right = cca.fit_box(lab_box, 420, 390)
    cca.paste_with_shadow(bn_a1, b_right, (SAFE_X1 - b_right.width - 14, CY - b_right.height // 2), (0, 14), 22, 65)
    cca.draw_brand_lockup(bn_a1, W // 2 - 12, CY + 6, dark_mode=False, scale=0.84, show_handle=True)
    p_a1 = os.path.join(OUT_DIR, "banner_A1_evergreen_box.png")
    bn_a1.convert("RGB").save(p_a1, "PNG")

    # A2: Clean Mascot Left + Balanced Large Typography Right (zero extra object)
    bn_a2 = make_studio_base()
    m_lg = cca.fit_box(mascot_bust, 395, 410)
    cca.paste_with_shadow(bn_a2, m_lg, (SAFE_X0 + 75, SAFE_Y1 - m_lg.height + 16), (0, 12), 20, 55)
    cca.draw_brand_lockup(bn_a2, W // 2 + 175, CY + 22, dark_mode=False, scale=0.95, show_handle=False)
    p_a2 = os.path.join(OUT_DIR, "banner_A2_clean_mascot.png")
    bn_a2.convert("RGB").save(p_a2, "PNG")

    # Preview comparison sheet
    pw, ph = 1280, 720
    sheet = Image.new("RGB", (pw + 80, (ph + 90) * 2 + 80), (22, 24, 22))
    ds = ImageDraw.Draw(sheet)
    f_hdr = cca.load_font(23, bold=True)
    f_lbl = cca.load_font(24, bold=True)
    ds.text((40, 24), "HOWBOXLAB — Revisi Banner Opsi A (2560x1440 • Kuning = Safe Area HP & Desktop)", font=f_hdr, fill=(245, 240, 230))

    sx0, sy0, sx1, sy1 = SAFE_X0 // 2, SAFE_Y0 // 2, SAFE_X1 // 2, SAFE_Y1 // 2
    for idx, (img, label) in enumerate([
        (bn_a1, "Opsi A1 (Recommended): Evergreen Cutaway Box (Gear + Bohlam + Pipa + Blueprint)"),
        (bn_a2, "Opsi A2: Super Clean (Maskot + Tipografi HOWBOXLAB saja, tanpa objek kanan)"),
    ]):
        y_off = 80 + idx * (ph + 90)
        ds.text((40, y_off), label, font=f_lbl, fill=(229, 170, 43))
        thumb = img.convert("RGB").resize((pw, ph), Image.Resampling.LANCZOS)
        ImageDraw.Draw(thumb).rectangle([sx0, sy0, sx1, sy1], outline=(255, 210, 60), width=3)
        sheet.paste(thumb, (40, y_off + 36))

    prev_path = os.path.join(OUT_DIR, "preview_banner_A_revisi.png")
    sheet.save(prev_path, "PNG")
    if ARTIFACT_DIR and os.path.isdir(ARTIFACT_DIR):
        sheet.save(os.path.join(ARTIFACT_DIR, "preview_banner_A_revisi.png"), "PNG")
    print("Saved:", p_a1, p_a2, prev_path)


if __name__ == "__main__":
    main()
