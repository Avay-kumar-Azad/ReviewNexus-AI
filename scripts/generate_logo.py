
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

# Project directories
BASE_DIR = Path(__file__).resolve().parent.parent
BRANDING_DIR = BASE_DIR / "assets" / "branding"

BRANDING_DIR.mkdir(parents=True, exist_ok=True)

# Brand colors
NAVY = "#0F172A"
PURPLE = "#7C3AED"
LIGHT_PURPLE = "#A78BFA"
BLUE = "#38BDF8"
WHITE = "#FFFFFF"
GRAY = "#64748B"
LIGHT_GRAY = "#CBD5E1"


def load_font(size, bold=False):
    """Load a Windows system font."""

    font_name = "segoeuib.ttf" if bold else "segoeui.ttf"
    font_path = Path("C:/Windows/Fonts") / font_name

    if font_path.exists():
        return ImageFont.truetype(str(font_path), size)

    return ImageFont.load_default(size=size)


def create_icon():
    """Create the ReviewNexus AI brand icon."""

    image = Image.new("RGBA", (512, 512), (0, 0, 0, 0))
    draw = ImageDraw.Draw(image)

    # Rounded navy background
    draw.rounded_rectangle(
        (0, 0, 511, 511),
        radius=110,
        fill=NAVY
    )

    # Customer review speech bubble
    bubble = [
        (100, 105),
        (412, 105),
        (412, 355),
        (240, 355),
        (150, 425),
        (150, 355),
        (100, 355),
        (100, 105)
    ]

    draw.line(
        bubble,
        fill=LIGHT_PURPLE,
        width=18,
        joint="curve"
    )

    # Analytics bars
    draw.rounded_rectangle(
        (155, 245, 200, 310),
        radius=10,
        fill=BLUE
    )

    draw.rounded_rectangle(
        (230, 195, 275, 310),
        radius=10,
        fill=PURPLE
    )

    draw.rounded_rectangle(
        (305, 145, 350, 310),
        radius=10,
        fill=LIGHT_PURPLE
    )

    return image


def create_full_logo(icon, dark=False):
    """Create a horizontal brand logo."""

    image = Image.new(
        "RGBA",
        (1800, 500),
        (0, 0, 0, 0)
    )

    draw = ImageDraw.Draw(image)

    resized_icon = icon.resize(
        (360, 360),
        Image.Resampling.LANCZOS
    )

    image.alpha_composite(resized_icon, (40, 70))

    title_font = load_font(110, bold=True)
    tagline_font = load_font(48)

    title_color = WHITE if dark else NAVY
    tagline_color = LIGHT_GRAY if dark else GRAY

    title = "ReviewNexus"

    draw.text(
        (450, 125),
        title,
        font=title_font,
        fill=title_color
    )

    title_width = draw.textlength(
        title,
        font=title_font
    )

    draw.text(
        (450 + title_width + 25, 125),
        "AI",
        font=title_font,
        fill=LIGHT_PURPLE if dark else PURPLE
    )

    draw.text(
        (455, 285),
        "Turn Reviews Into Intelligence.",
        font=tagline_font,
        fill=tagline_color
    )

    return image


def main():
    icon = create_icon()

    icon.save(BRANDING_DIR / "logo_icon.png")

    light_logo = create_full_logo(icon, dark=False)
    light_logo.save(BRANDING_DIR / "logo_light.png")

    dark_logo = create_full_logo(icon, dark=True)
    dark_logo.save(BRANDING_DIR / "logo_dark.png")

    print("=" * 55)
    print("ReviewNexus AI branding generated successfully")
    print("=" * 55)

    for file in sorted(BRANDING_DIR.glob("*.png")):
        print(f"Created: {file.name}")

    print(f"\nLocation: {BRANDING_DIR}")


if __name__ == "__main__":
    main()
