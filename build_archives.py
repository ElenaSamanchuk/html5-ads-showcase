import argparse
import re
import zipfile
from pathlib import Path


def slugify(value: str) -> str:
    value = value.strip().lower()
    value = re.sub(r"[^a-z0-9_-]+", "-", value)
    value = re.sub(r"-{2,}", "-", value)
    return value.strip("-") or "headline"


def collect_assets(index_html: str) -> list[str]:
    matches = re.findall(r'assets/[^"\'\)\s]+', index_html)
    # Keep order of appearance, remove duplicates
    unique = []
    seen = set()
    for item in matches:
        if item not in seen:
            seen.add(item)
            unique.append(item)
    return unique


def make_vk_html(base_html: str) -> str:
    # VK uses %link1%; no Yandex API block required.
    block = (
        '        var clickArea = document.getElementById("click_area");\n'
        '        if (clickArea && window.yandexHTML5BannerApi && typeof window.yandexHTML5BannerApi.getClickURLNum === "function") {\n'
        '          var yandexUrl = window.yandexHTML5BannerApi.getClickURLNum(1);\n'
        '          if (yandexUrl) clickArea.href = yandexUrl;\n'
        "        }\n"
    )
    return base_html.replace(block, "")


def make_yandex_html(base_html: str) -> str:
    # Yandex click is provided by API. Keep fallback harmless for local preview.
    html = base_html.replace('href="%link1%"', 'href="#"')
    return html


def build_zip(zip_path: Path, index_html: str, assets: list[str], root: Path) -> None:
    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("index.html", index_html)
        for rel in assets:
            abs_path = root / rel
            if abs_path.exists():
                archive.write(abs_path, rel)


def main() -> None:
    parser = argparse.ArgumentParser(description="Build separate VK and Yandex banner archives.")
    parser.add_argument("--size", required=True, help="Banner size, e.g. 300x250")
    parser.add_argument("--segment", required=True, help="Audience segment, e.g. m or zh")
    parser.add_argument("--headline", required=True, help="Headline slug, e.g. do-leta")
    parser.add_argument("--source", default="index.html", help="Source HTML file")
    parser.add_argument(
        "--platform",
        choices=["all", "vk", "yandex"],
        default="all",
        help="Build only selected platform archive or both",
    )
    args = parser.parse_args()

    root = Path(__file__).resolve().parent
    source_path = root / args.source
    base_html = source_path.read_text(encoding="utf-8")
    assets = collect_assets(base_html)

    size = slugify(args.size)
    segment = slugify(args.segment)
    headline = slugify(args.headline)

    vk_name = f"{size}_{segment}_{headline}_vk.zip"
    yandex_name = f"{size}_{segment}_{headline}_yandex.zip"

    if args.platform in ("all", "vk"):
        build_zip(root / vk_name, make_vk_html(base_html), assets, root)
        print(vk_name)
    if args.platform in ("all", "yandex"):
        build_zip(root / yandex_name, make_yandex_html(base_html), assets, root)
        print(yandex_name)


if __name__ == "__main__":
    main()
