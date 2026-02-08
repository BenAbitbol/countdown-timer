"""
Countdown Timer Image Generator v2
Generates animated GIF countdown timers with bold, professional styling.
"""

import io
import os
import struct
from datetime import datetime, timezone
from PIL import Image, ImageDraw, ImageFont

# ─── Language translations ────────────────────────────────────────────────────
TRANSLATIONS = {
    "en": {"days": "DAYS", "hours": "HOURS", "minutes": "MINUTES", "seconds": "SECONDS", "expired": "TIME'S UP"},
    "fr": {"days": "JOURS", "hours": "HEURES", "minutes": "MINUTES", "seconds": "SECONDES", "expired": "EXPIRÉ"},
    "es": {"days": "DÍAS", "hours": "HORAS", "minutes": "MINUTOS", "seconds": "SEGUNDOS", "expired": "EXPIRADO"},
    "de": {"days": "TAGE", "hours": "STUNDEN", "minutes": "MINUTEN", "seconds": "SEKUNDEN", "expired": "ABGELAUFEN"},
    "it": {"days": "GIORNI", "hours": "ORE", "minutes": "MINUTI", "seconds": "SECONDI", "expired": "SCADUTO"},
    "pt": {"days": "DIAS", "hours": "HORAS", "minutes": "MINUTOS", "seconds": "SEGUNDOS", "expired": "EXPIRADO"},
    "nl": {"days": "DAGEN", "hours": "UREN", "minutes": "MINUTEN", "seconds": "SECONDEN", "expired": "VERLOPEN"},
    "pl": {"days": "DNI", "hours": "GODZINY", "minutes": "MINUTY", "seconds": "SEKUNDY", "expired": "WYGASŁO"},
    "sv": {"days": "DAGAR", "hours": "TIMMAR", "minutes": "MINUTER", "seconds": "SEKUNDER", "expired": "UTGÅNGEN"},
    "da": {"days": "DAGE", "hours": "TIMER", "minutes": "MINUTTER", "seconds": "SEKUNDER", "expired": "UDLØBET"},
    "no": {"days": "DAGER", "hours": "TIMER", "minutes": "MINUTTER", "seconds": "SEKUNDER", "expired": "UTLØPT"},
    "fi": {"days": "PÄIVÄÄ", "hours": "TUNTIA", "minutes": "MINUUTTIA", "seconds": "SEKUNTIA", "expired": "VANHENTUNUT"},
    "ru": {"days": "ДНЕЙ", "hours": "ЧАСОВ", "minutes": "МИНУТ", "seconds": "СЕКУНД", "expired": "ИСТЕКЛО"},
    "ja": {"days": "日", "hours": "時間", "minutes": "分", "seconds": "秒", "expired": "期限切れ"},
    "zh": {"days": "天", "hours": "时", "minutes": "分", "seconds": "秒", "expired": "已过期"},
    "ko": {"days": "일", "hours": "시간", "minutes": "분", "seconds": "초", "expired": "만료"},
    "ar": {"days": "أيام", "hours": "ساعات", "minutes": "دقائق", "seconds": "ثواني", "expired": "انتهى"},
    "tr": {"days": "GÜN", "hours": "SAAT", "minutes": "DAKİKA", "seconds": "SANİYE", "expired": "SONA ERDİ"},
    "ro": {"days": "ZILE", "hours": "ORE", "minutes": "MINUTE", "seconds": "SECUNDE", "expired": "EXPIRAT"},
    "cs": {"days": "DNY", "hours": "HODINY", "minutes": "MINUTY", "seconds": "SEKUNDY", "expired": "VYPRŠELO"},
    "hu": {"days": "NAP", "hours": "ÓRA", "minutes": "PERC", "seconds": "MÁSODPERC", "expired": "LEJÁRT"},
}


def hex_to_rgb(hex_color: str) -> tuple:
    """Convert hex color string to RGB tuple."""
    hex_color = hex_color.lstrip('#')
    if len(hex_color) == 3:
        hex_color = ''.join(c * 2 for c in hex_color)
    return tuple(int(hex_color[i:i+2], 16) for i in (0, 2, 4))


def get_remaining_time(target_timestamp: int, offset_seconds: int = 0) -> dict:
    """Calculate remaining time from now to target timestamp."""
    now = datetime.now(timezone.utc)
    target = datetime.fromtimestamp(target_timestamp, tz=timezone.utc)
    diff = target - now
    total_seconds = int(diff.total_seconds()) - offset_seconds

    if total_seconds <= 0:
        return {"days": 0, "hours": 0, "minutes": 0, "seconds": 0, "expired": True}

    days = total_seconds // 86400
    hours = (total_seconds % 86400) // 3600
    minutes = (total_seconds % 3600) // 60
    seconds = total_seconds % 60

    return {"days": days, "hours": hours, "minutes": minutes, "seconds": seconds, "expired": False}


def _get_script_dir():
    """Get the directory where this script lives."""
    return os.path.dirname(os.path.abspath(__file__))


# ─── Font registry ───────────────────────────────────────────────────────────
# Maps font family names to (bold_filename, medium_filename) in /fonts/
FONT_FAMILIES = {
    "Poppins":      ("Poppins-Bold.ttf",      "Poppins-Medium.ttf"),
    "Roboto":       ("Roboto-Bold.ttf",        "Roboto-Medium.ttf"),
    "Lato":         ("Lato-Bold.ttf",          "Lato-Regular.ttf"),
    "Montserrat":   ("Montserrat-Bold.ttf",    "Montserrat-Medium.ttf"),
    "Open Sans":    ("OpenSans-Bold.ttf",      "OpenSans-Medium.ttf"),
    "Oswald":       ("Oswald-Bold.ttf",        "Oswald-Medium.ttf"),
    "Bebas Neue":   ("BebasNeue-Regular.ttf",  "BebasNeue-Regular.ttf"),
    "Raleway":      ("Raleway-Bold.ttf",       "Raleway-Medium.ttf"),
}

DEFAULT_FONT = "Poppins"


def _load_font(size: int, bold: bool = True, font_family: str = None):
    """Load the best available font at given size. Supports multiple font families."""
    script_dir = _get_script_dir()
    family = font_family or DEFAULT_FONT

    # Try requested font family first
    if family in FONT_FAMILIES:
        bold_file, medium_file = FONT_FAMILIES[family]
        target_file = bold_file if bold else medium_file
        path = os.path.join(script_dir, "fonts", target_file)
        try:
            return ImageFont.truetype(path, size)
        except (OSError, IOError):
            pass

    # Fallback to Poppins
    if family != DEFAULT_FONT:
        bold_file, medium_file = FONT_FAMILIES[DEFAULT_FONT]
        target_file = bold_file if bold else medium_file
        path = os.path.join(script_dir, "fonts", target_file)
        try:
            return ImageFont.truetype(path, size)
        except (OSError, IOError):
            pass

    # System font fallbacks
    if bold:
        paths = [
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
            "/System/Library/Fonts/Helvetica.ttc",
            "/Library/Fonts/Arial Bold.ttf",
        ]
    else:
        paths = [
            "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
            "/System/Library/Fonts/Helvetica.ttc",
            "/Library/Fonts/Arial.ttf",
        ]
    for path in paths:
        try:
            return ImageFont.truetype(path, size)
        except (OSError, IOError):
            continue
    return ImageFont.load_default()


def _draw_single_frame(
    remaining: dict,
    labels: dict,
    bg_rgb: tuple,
    digit_rgb: tuple,
    label_rgb: tuple,
    show_days: bool,
    width: int,
    height: int,
    transparent: bool,
    font_family: str = None,
) -> Image.Image:
    """Draw a single countdown frame with improved Sendtric-like design."""

    # ── Fonts ──
    # Bigger, bolder digits for a more imposing look
    digit_size = max(32, int(height * 0.58))
    label_size = max(10, int(height * 0.12))
    sep_size = max(24, int(height * 0.44))

    digit_font = _load_font(digit_size, bold=True, font_family=font_family)
    label_font = _load_font(label_size, bold=False, font_family=font_family)
    sep_font = _load_font(sep_size, bold=True, font_family=font_family)

    # ── Create image ──
    if transparent:
        img = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    else:
        img = Image.new("RGB", (width, height), bg_rgb)
    draw = ImageDraw.Draw(img)

    if remaining["expired"]:
        expired_text = labels["expired"]
        exp_font = _load_font(int(digit_size * 0.6), bold=True, font_family=font_family)
        bbox = draw.textbbox((0, 0), expired_text, font=exp_font)
        tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
        draw.text(((width - tw) // 2, (height - th) // 2 - bbox[1]), expired_text, fill=digit_rgb, font=exp_font)
        return img

    # ── Build segments ──
    segments = []
    if show_days:
        segments.append((f"{remaining['days']:02d}", labels["days"]))
    segments.append((f"{remaining['hours']:02d}", labels["hours"]))
    segments.append((f"{remaining['minutes']:02d}", labels["minutes"]))
    segments.append((f"{remaining['seconds']:02d}", labels["seconds"]))

    # ── Measure ──
    sample_bbox = draw.textbbox((0, 0), "00", font=digit_font)
    digit_w = sample_bbox[2] - sample_bbox[0]
    digit_h = sample_bbox[3] - sample_bbox[1]
    digit_y_offset = sample_bbox[1]

    sep_bbox = draw.textbbox((0, 0), ":", font=sep_font)
    sep_w = sep_bbox[2] - sep_bbox[0]
    sep_h = sep_bbox[3] - sep_bbox[1]
    sep_y_offset = sep_bbox[1]

    # Spacing — slightly wider gaps for cleaner look
    block_gap = int(width * 0.025)
    n = len(segments)
    total_w = (digit_w * n) + (sep_w * (n - 1)) + (block_gap * 2 * (n - 1))

    # ── Vertical layout — improved spacing ──
    label_gap = int(height * 0.06)
    total_content_h = digit_h + label_gap + label_size
    start_y = (height - total_content_h) // 2
    digit_y = start_y
    label_y = digit_y + digit_h + label_gap

    # ── Horizontal start (centered) ──
    start_x = (width - total_w) // 2
    cx = start_x

    for i, (value, label) in enumerate(segments):
        # Draw digit pair — centered within digit_w
        val_bbox = draw.textbbox((0, 0), value, font=digit_font)
        val_w = val_bbox[2] - val_bbox[0]
        dx = cx + (digit_w - val_w) // 2
        draw.text((dx, digit_y - digit_y_offset), value, fill=digit_rgb, font=digit_font)

        # Draw label — centered under digits
        lbl_bbox = draw.textbbox((0, 0), label, font=label_font)
        lbl_w = lbl_bbox[2] - lbl_bbox[0]
        lx = cx + (digit_w - lbl_w) // 2
        draw.text((lx, label_y - lbl_bbox[1]), label, fill=label_rgb, font=label_font)

        cx += digit_w

        # Draw separator
        if i < n - 1:
            cx += block_gap
            # Vertically center the colon relative to digits
            sep_cy = digit_y + (digit_h - sep_h) // 2
            draw.text((cx, sep_cy - sep_y_offset), ":", fill=digit_rgb, font=sep_font)
            cx += sep_w + block_gap

    return img


def generate_countdown_image(
    target_timestamp: int,
    bg_color: str = "ffffff",
    digit_color: str = "000000",
    label_color: str = "666666",
    lang: str = "en",
    width: int = 600,
    height: int = 130,
    show_days: bool = True,
    transparent: bool = False,
    font_family: str = None,
    **kwargs,
) -> bytes:
    """Generate a static PNG countdown image."""
    labels = TRANSLATIONS.get(lang, TRANSLATIONS["en"])
    bg_rgb = hex_to_rgb(bg_color)
    digit_rgb = hex_to_rgb(digit_color)
    label_rgb = hex_to_rgb(label_color)
    remaining = get_remaining_time(target_timestamp)

    img = _draw_single_frame(remaining, labels, bg_rgb, digit_rgb, label_rgb, show_days, width, height, transparent, font_family=font_family)

    buf = io.BytesIO()
    img.save(buf, format="PNG", optimize=True)
    buf.seek(0)
    return buf.getvalue()


def generate_animated_gif(
    target_timestamp: int,
    bg_color: str = "ffffff",
    digit_color: str = "000000",
    label_color: str = "666666",
    lang: str = "en",
    width: int = 600,
    height: int = 130,
    show_days: bool = True,
    frames: int = 30,
    frame_duration: int = 1000,
    font_family: str = None,
    **kwargs,
) -> bytes:
    """
    Generate an animated GIF countdown.
    Each frame shows the countdown 1 second later, creating a ticking effect.
    Most email clients will play the GIF animation, making it look live.
    """
    labels = TRANSLATIONS.get(lang, TRANSLATIONS["en"])
    bg_rgb = hex_to_rgb(bg_color)
    digit_rgb = hex_to_rgb(digit_color)
    label_rgb = hex_to_rgb(label_color)

    images = []
    for offset in range(frames):
        remaining = get_remaining_time(target_timestamp, offset_seconds=offset)
        frame = _draw_single_frame(remaining, labels, bg_rgb, digit_rgb, label_rgb, show_days, width, height, False, font_family=font_family)
        # Convert to P mode (palette) for smaller GIF
        frame_p = frame.quantize(colors=64, method=Image.Quantize.MEDIANCUT)
        images.append(frame_p)

        if remaining["expired"]:
            break

    if len(images) == 1:
        buf = io.BytesIO()
        images[0].save(buf, format="GIF", optimize=True)
        buf.seek(0)
        return buf.getvalue()

    buf = io.BytesIO()
    images[0].save(
        buf,
        format="GIF",
        save_all=True,
        append_images=images[1:],
        duration=frame_duration,
        loop=0,
        optimize=True,
    )
    buf.seek(0)
    return buf.getvalue()


# ─── Test ─────────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    import time
    target = int(time.time()) + 86400 * 3 + 3600 * 5 + 60 * 42 + 17

    # Static PNG
    png = generate_countdown_image(target, bg_color="000000", digit_color="ffffff", label_color="aaaaaa", lang="fr", width=600, height=130)
    with open("/tmp/v2_static.png", "wb") as f:
        f.write(png)
    print(f"Static PNG: /tmp/v2_static.png ({len(png)} bytes)")

    # Animated GIF — dark theme
    gif = generate_animated_gif(target, bg_color="000000", digit_color="ffffff", label_color="aaaaaa", lang="fr", width=600, height=130, frames=5)
    with open("/tmp/v2_animated.gif", "wb") as f:
        f.write(gif)
    print(f"Animated GIF: /tmp/v2_animated.gif ({len(gif)} bytes)")

    # Animated GIF — light theme
    gif2 = generate_animated_gif(target, bg_color="ffffff", digit_color="1a1a1a", label_color="666666", lang="en", width=600, height=130, frames=5)
    with open("/tmp/v2_light.gif", "wb") as f:
        f.write(gif2)
    print(f"Light GIF: /tmp/v2_light.gif ({len(gif2)} bytes)")

    # White on blue
    gif3 = generate_animated_gif(target, bg_color="1d4ed8", digit_color="ffffff", label_color="bfdbfe", lang="fr", width=600, height=130, frames=5)
    with open("/tmp/v2_blue.gif", "wb") as f:
        f.write(gif3)
    print(f"Blue GIF: /tmp/v2_blue.gif ({len(gif3)} bytes)")
