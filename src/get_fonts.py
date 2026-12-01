"""Downloads the carousel fonts (SIL Open Font License) and writes static instances to tools/fonts/.

Merriweather and Nunito Sans are variable fonts in the Google Fonts repository; matplotlib needs
one file per weight, so the weights used by the carousel are instantiated with fontTools. The
source files are taken from a fixed commit, so the fonts are the same on every machine.

Usage:
    python src/get_fonts.py
"""

import urllib.request

from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont

from data import ROOT

FONTS = ROOT / "tools" / "fonts"
COMMIT = "3be84ecb1cb6f259e6766badc72d86fcb28f5232"
BASE = f"https://raw.githubusercontent.com/google/fonts/{COMMIT}/ofl"
SOURCES = {"merriweather": ("merriweather", "Merriweather%5Bopsz,wdth,wght%5D.ttf"),
           "nunitosans": ("nunitosans", "NunitoSans%5BYTLC,opsz,wdth,wght%5D.ttf")}
INSTANCES = [("merriweather", {"wght": 700, "wdth": 100, "opsz": 18}, "Merriweather", "Bold"),
             ("nunitosans", {"wght": 400, "wdth": 100, "opsz": 12, "YTLC": 500}, "Nunito Sans", "Regular"),
             ("nunitosans", {"wght": 700, "wdth": 100, "opsz": 12, "YTLC": 500}, "Nunito Sans", "Bold")]


def download():
    (FONTS / "src").mkdir(parents=True, exist_ok=True)
    for name, (folder, file) in SOURCES.items():
        for remote, local in ((file, f"{name}.ttf"), ("OFL.txt", f"OFL-{name}.txt")):
            target = FONTS / "src" / local
            if not target.exists():
                urllib.request.urlretrieve(f"{BASE}/{folder}/{remote}", target)


def instantiate(source, axes, family, style):
    """A static font at the given axis values, named as its own family and style."""
    static = instantiateVariableFont(TTFont(FONTS / "src" / f"{source}.ttf"), axes, updateFontNames=False)
    names = static["name"]
    for record in list(names.names):
        if record.nameID in (1, 2, 4, 6, 16, 17):
            names.removeNames(nameID=record.nameID)
    names.setName(family, 1, 3, 1, 0x409)
    names.setName(style, 2, 3, 1, 0x409)
    names.setName(f"{family} {style}", 4, 3, 1, 0x409)
    names.setName(f"{family.replace(' ', '')}-{style}", 6, 3, 1, 0x409)
    static["OS/2"].usWeightClass = axes["wght"]
    path = FONTS / f"{family.replace(' ', '')}-{style}.ttf"
    static.save(path)
    return path


def main():
    download()
    for source, axes, family, style in INSTANCES:
        print(f"Saved {instantiate(source, axes, family, style).relative_to(ROOT).as_posix()}")


if __name__ == "__main__":
    main()
