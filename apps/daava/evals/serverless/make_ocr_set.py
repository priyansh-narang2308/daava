"""Generate the synthetic chit-photo OCR set (fictional shops; handwriting-style fonts, tilt, blur, shadow).

These are rendered images, not real handwriting. Writes data/images/ocr_set/*.jpg and truth.json.
"""
from __future__ import annotations
import json, random
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "data/images/ocr_set"
S = "/System/Library/Fonts/Supplemental/"
F = {"bradley": S + "Bradley Hand Bold.ttf", "chalk": S + "Chalkduster.ttf", "marker": "/System/Library/Fonts/MarkerFelt.ttc",
     "note": "/System/Library/Fonts/Noteworthy.ttc", "snell": S + "SnellRoundhand.ttc",
     "deva": S + "ITFDevanagari.ttc", "deva2": "/System/Library/Fonts/Kohinoor.ttc", "deva3": S + "DevanagariMT.ttc"}
# id, language, font, tilt, blur, lines (the expected phrases are lines marked with *)
CHITS = [
    ("c1", "hi-Latn", "chalk", -4, 1.6, ["*Sharma Kirana Store", "*crunchy bites bada pack", "*60 peti", "nov ka claim"]),
    ("c2", "hi-Latn", "marker", 5, 1.2, ["*Gupta General Store", "*choco wafer chhota", "*25 peti", "scheme wala"]),
    ("c3", "hi-Latn", "snell", -2, 1.0, ["*Agarwal Traders", "*masala munch namkeen", "*30 peti"]),
    ("c4", "en", "note", 3, 2.0, ["*Jain Super Bazaar", "*Crunchy Bites 75g", "*45 cases", "Invoice NTL/26-27/1180"]),
    ("c5", "hi-Deva", "deva", -3, 1.2, ["*गुप्ता जी की दुकान", "*क्रंची बाइट्स बड़ा पैक", "*35 पेटी"]),
    ("c6", "hi-Deva", "deva2", 4, 1.6, ["*शर्मा किराना", "*चॉको वेफर", "*20 पेटी", "नवंबर का क्लेम"]),
    ("c7", "hi-Deva", "deva3", -5, 1.8, ["*वर्मा प्रोविज़न स्टोर", "*मसाला मंच नमकीन", "*50 पेटी"]),
    ("c8", "mixed", "bradley", 2, 1.4, ["*Verma Provision", "*crunchy bites chhota pack", "*40 peti"]),
]


def render(cid, font, tilt, blur, lines, seed):
    random.seed(seed)
    W, H = 1000, 220 + 150 * len(lines)
    paper = Image.new("RGB", (W, H), (244, 239, 222))
    d = ImageDraw.Draw(paper)
    for y in range(150, H, 75):
        d.line([(30, y), (W - 30, y)], fill=(175, 198, 222), width=2)
    f = ImageFont.truetype(F[font], 62)
    y = 80
    for t in lines:
        d.text((90 + random.randint(-10, 10), y + random.randint(-8, 8)), t.lstrip("*"), font=f, fill=(25, 35, 105))
        y += 150
    paper = paper.rotate(tilt, expand=True, fillcolor=(85, 74, 62), resample=Image.BICUBIC)
    bg = Image.new("RGB", (paper.width + 100, paper.height + 100), (85, 74, 62))
    bg.paste(paper, (50, 50))
    shade = Image.new("L", bg.size, 0)
    sd = ImageDraw.Draw(shade)
    for i in range(bg.height):
        sd.line([(0, i), (bg.width, i)], fill=int(70 * i / bg.height))
    bg = Image.composite(Image.new("RGB", bg.size, (0, 0, 0)), bg, shade)
    bg = bg.filter(ImageFilter.GaussianBlur(blur)).resize((800, int(800 * bg.height / bg.width)))
    bg.save(OUT / f"{cid}.jpg", quality=65)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    truth = []
    for i, (cid, lang, font, tilt, blur, lines) in enumerate(CHITS):
        render(cid, font, tilt, blur, lines, i)
        truth.append({"id": cid, "file": f"{cid}.jpg", "language": lang, "font": font,
                      "expect": [l[1:] for l in lines if l.startswith("*")]})
    (OUT / "truth.json").write_text(json.dumps({"note": "Synthetic rendered chits, fictional shops. Not real handwriting.", "items": truth},
                                               ensure_ascii=False, indent=2))
    print(len(truth), "chits ->", OUT.relative_to(ROOT))


if __name__ == "__main__":
    main()
