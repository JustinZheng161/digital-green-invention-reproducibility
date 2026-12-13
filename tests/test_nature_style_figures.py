"""Check released semantic figure assets, optionally including local PDFs."""

import argparse
import json
from pathlib import Path
import subprocess
from xml.etree import ElementTree

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "results/nature_style_figures"
EXPECTED = ("Figure 1", "Figure 2", "Figure A1", "Figure B1", "Figure B2", "Figure C1", "Figure D1")
SVG_TAG = "{http://www.w3.org/2000/svg}"
FORMATS = ("png", "tiff", "svg")


def require(condition, explanation):
    if not condition:
        raise ValueError(explanation)


def check_assets(require_pdf=False):
    manifest = json.loads((OUT / "nature_style_figure_manifest.json").read_text(encoding="utf-8"))
    require(manifest["style"] == "Nature-inspired graphical style (not a claim of journal acceptance)",
            "Unexpected figure style or scope caption")
    require(manifest["style_basis"] == "docs/NATURE_STYLE_FIGURE_GUIDE.md"
            and (ROOT / manifest["style_basis"]).is_file(), "Missing figure-style provenance")
    require(tuple(item["figure"] for item in manifest["figures"]) == EXPECTED,
            "Incorrect list or order of figure records")

    stems = set()
    for item in manifest["figures"]:
        stem = item["semantic_stem"]
        require(stem.startswith("figure_") and "image" not in stem.lower() and stem not in stems
                and Path(stem).name == stem, f"Invalid or duplicate semantic stem: {stem}")
        stems.add(stem)
        require(item["raster_dpi"] == 600 and item["colour_space"] == "RGB"
                and item["tiff_compression"] == "LZW", f"{stem}: wrong manifest raster settings")
        paths = {fmt: OUT / f"{stem}.{fmt}" for fmt in (*FORMATS, "pdf")}
        require(item["outputs"] == {fmt: path.relative_to(ROOT).as_posix() for fmt, path in paths.items()},
                f"{stem}: unexpected output paths or formats")
        for fmt in (*FORMATS, "pdf") if require_pdf else FORMATS:
            path = paths[fmt]
            require(path.is_file() and path.stat().st_size > 1000, f"{stem}: missing or empty {fmt}")
            require(path.resolve().parent == OUT.resolve(), f"{stem}: asset resolves outside the figure folder")
        dimensions = set()
        for fmt in ("png", "tiff"):
            with Image.open(paths[fmt]) as image:
                require(image.format == fmt.upper() and image.mode == "RGB",
                        f"{stem}: invalid format or colour space for {fmt}")
                dpi = image.info.get("dpi")
                require(dpi and len(dpi) == 2 and all(abs(value - 600) < 1 for value in dpi),
                        f"{stem}: invalid raster resolution for {fmt}")
                if fmt == "tiff":
                    require(image.tag_v2.get(259) == 5, f"{stem}: TIFF is not LZW-compressed")
                image.load()  # Decode every raster to catch truncated or corrupt assets.
                dimensions.add(image.size)
        require(len(dimensions) == 1, f"{stem}: PNG/TIFF dimensions differ")
        svg = ElementTree.parse(paths["svg"])
        require(svg.getroot().tag == SVG_TAG + "svg"
                and svg.find(".//" + SVG_TAG + "text") is not None
                and svg.find(".//" + SVG_TAG + "path") is not None, f"{stem}: invalid/edit-flattened SVG")
        if item["figure"] == "Figure B2":
            require(svg.find(".//" + SVG_TAG + "pattern") is not None, f"{stem}: missing hatch pattern")
        if require_pdf:
            fonts = subprocess.check_output(["pdffonts", str(paths["pdf"])], text=True, timeout=15)
            require("TrueType" in fonts, f"{stem}: PDF does not embed TrueType-compatible fonts")

    contact = OUT / "nature_style_figure_contact_sheet.png"
    with Image.open(contact) as image:
        require(image.format == "PNG" and image.mode == "RGB", "Invalid contact sheet")
        image.verify()
    print("PASS: 7 figures, 21 released PNG/TIFF/SVG assets, and contact sheet validated.")
    print("Local PDF font checks passed." if require_pdf else "Local PDF delivery was not checked.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--require-pdf", action="store_true", help="also require and inspect locally built PDFs")
    args = parser.parse_args()
    try:
        check_assets(args.require_pdf)
    except (OSError, ValueError, KeyError, ElementTree.ParseError, subprocess.SubprocessError) as exc:
        parser.exit(1, f"Figure check failed: {exc}\n")


if __name__ == "__main__":
    main()
