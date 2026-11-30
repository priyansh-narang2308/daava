"""Make clearly-labelled SYNTHETIC media for pipeline smoke tests (not validation).

  data/speech_synthetic/*.wav  macOS `say` voices (Lekha hi_IN, Rishi en_IN) reading fictional lines
  data/images/invoice_01.png   a clean printed fictional invoice rendered with Pillow

Synthetic TTS is far cleaner than a real voice note (no noise, no code-switch
accent, no WhatsApp Opus compression), so any WER on it is a lower bound.
Run: python3 make_synthetic_media.py   (macOS only for the audio part)
"""
import csv, json, subprocess, wave
from pathlib import Path

HERE = Path(__file__).parent
SP, IM = HERE / "data" / "speech_synthetic", HERE / "data" / "images"
SP.mkdir(parents=True, exist_ok=True); IM.mkdir(parents=True, exist_ok=True)

LINES = [  # (file, voice, transcript) - fictional
    ("s01.wav", "Lekha", "Payment next Monday tak kar denge, chauvan hazaar wala bill"),
    ("s02.wav", "Lekha", "Bhaiya dhai lakh ka cheque pandrah tarikh ko dalwa denge"),
    ("s03.wav", "Lekha", "Rate chaar sau paanch pe fix hua tha, aapne chaar sau bees laga diya"),
    ("s04.wav", "Lekha", "गुरुवार तक अस्सी पेटी आटा भेज देना"),
    ("s05.wav", "Rishi", "Sharma Traders promised to pay fifty four thousand rupees against invoice twenty forty one"),
    ("s06.wav", "Rishi", "Forty cartons arrived damaged, please send a credit note"),
]
rows = []
for f, voice, text in LINES:
    aiff = SP / (f[:-4] + ".aiff")
    subprocess.run(["say", "-v", voice, "-o", str(aiff), text], check=True)
    subprocess.run(["afconvert", "-f", "WAVE", "-d", "LEI16@16000", "-c", "1", str(aiff), str(SP / f)], check=True)
    aiff.unlink()
    with wave.open(str(SP / f)) as w:
        secs = round(w.getnframes() / w.getframerate(), 2)
    rows.append({"file": f, "speaker_id": f"tts:{voice}", "seconds": secs, "transcript": text, "synthetic": "yes"})
with (SP / "gold.csv").open("w", newline="", encoding="utf-8") as fh:
    w = csv.DictWriter(fh, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
(SP / "SYNTHETIC_README.md").write_text("# SYNTHETIC speech\nmacOS TTS output. Pipeline smoke test only. Never report these numbers as Hinglish ASR validation.\n")

from PIL import Image, ImageDraw, ImageFont
img = Image.new("RGB", (900, 600), "white"); d = ImageDraw.Draw(img)
try:
    big = ImageFont.truetype("/System/Library/Fonts/Helvetica.ttc", 30); f = ImageFont.truetype("/System/Library/Fonts/Helvetica.ttc", 22)
except OSError:
    big = f = ImageFont.load_default()
y = 30
for txt, font in [("TAX INVOICE  (FICTIONAL TEST DOCUMENT)", big), ("Seller: Gupta Wholesale, Indore", f), ("Buyer: Sharma Traders", f),
                  ("Invoice No: INV-2041        Date: 03/10/2026", f), ("", f),
                  ("Item                         Qty     Rate      Amount", f), ("Tata Salt 1kg (carton)       120     450       54000", f),
                  ("", f), ("Total: Rs 54,000", big), ("Credit: 30 days", f)]:
    d.text((40, y), txt, fill="black", font=font); y += 44
img.save(IM / "invoice_01.png")
(IM / "gold.json").write_text(json.dumps({"invoice_01.png": {"invoice_no": "INV-2041", "total": "54000", "buyer": "Sharma Traders", "qty": "120", "date": "03/10/2026"}}, indent=1))
print("synthetic audio:", [r["file"] for r in rows], "| image: invoice_01.png")
