"""生成 DayPlan 应用图标 (PNG + ICO)"""
from PIL import Image, ImageDraw, ImageFont
from pathlib import Path

OUT_DIR = Path(__file__).parent / "app" / "resources"
OUT_DIR.mkdir(parents=True, exist_ok=True)

# 颜色
BG_COLOR = (255, 138, 101, 255)   # 暖橙 #FF8A65
TEXT_COLOR = (255, 255, 255, 255)
RING_COLOR = (255, 87, 34, 255)   # 深橙边 #FF5722


def find_font(size: int):
    candidates = [
        r"C:\Windows\Fonts\msyh.ttc",
        r"C:\Windows\Fonts\msyhbd.ttc",
        r"C:\Windows\Fonts\msyh.ttf",
        r"C:\Windows\Fonts\arialbd.ttf",
        r"C:\Windows\Fonts\arial.ttf",
    ]
    for p in candidates:
        try:
            return ImageFont.truetype(p, size)
        except Exception:
            continue
    return ImageFont.load_default()


def make_icon(size: int) -> Image.Image:
    """生成单尺寸图标（透明背景 + 圆 + 字母）"""
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    pad = max(1, size // 32)
    ring_w = max(1, size // 32)
    d.ellipse([pad, pad, size - pad - 1, size - pad - 1],
              fill=BG_COLOR, outline=RING_COLOR, width=ring_w)
    font = find_font(int(size * 0.55))
    text = "D"
    bbox = d.textbbox((0, 0), text, font=font)
    tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
    x = (size - tw) / 2 - bbox[0]
    y = (size - th) / 2 - bbox[1] - size * 0.04
    d.text((x, y), text, fill=TEXT_COLOR, font=font)
    return img


def main():
    # 高清 PNG
    big = make_icon(512)
    big.save(OUT_DIR / "icon.png", "PNG")
    print(f"已生成: icon.png  (512x512)")

    # 多尺寸 ICO - 用标准 sizes 参数
    # PIL 会自动从最大的源图缩放
    ico_sizes = [(16, 16), (24, 24), (32, 32), (48, 48), (64, 64),
                 (128, 128), (256, 256)]
    big.save(OUT_DIR / "icon.ico", format="ICO", sizes=ico_sizes)
    print(f"已生成: icon.ico  (sizes: {ico_sizes})")

    # 验证
    from PIL import Image as Img
    test = Img.open(OUT_DIR / "icon.ico")
    print(f"验证 - ICO 内尺寸: {sorted(test.info.get('sizes', []))}")


if __name__ == "__main__":
    main()
