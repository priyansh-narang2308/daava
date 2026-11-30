# Real speech recording protocol (X1 / X1b)

Status: **no real recordings exist yet.** X1 and X1b report NOT_RUN until this folder holds them.
`../speech_synthetic/` holds macOS TTS clips, which are a pipeline smoke test only and never count as validation.

## Consent (read aloud or sign before recording)
> "I am recording scripted, fictional sentences for a hackathon speech-recognition test. The sentences contain no real
> personal or business information. The audio will be sent to Superlinked SIE (openai/whisper-large-v3-turbo) for
> transcription and kept only in this project folder. I can withdraw and have my clips deleted at any time."
Record each speaker's consent as `consent_<speaker_id>.txt` (date, speaker_id, "yes"). Use speaker ids such as `spk1`, not names.

## What to record
- 30 prompts in `prompts.csv` (20 Hinglish, 4 Devanagari read as Hindi, 6 Indian English). Read naturally; numbers the way you would say them ("chauvan hazaar", "dhai lakh").
- Target: **2–3 speakers × 30 = 60–90 clips.** Minimum for a PASS verdict: 20 real clips.
- Record as WhatsApp voice notes sent to yourself (a self-chat), then export. That gives real Opus/OGG compression. A plain phone recorder (m4a/wav) is acceptable; note which in `device`.
- Mix conditions: about 1/3 quiet room, 1/3 with fan/traffic noise, 1/3 fast speech.
- Do **not** use real recordings of business calls, family finance, or anyone who has not consented.

## Files
Put clips here as `v01_spk1.ogg` etc. and write `gold.csv` with columns:
`file,speaker_id,seconds,transcript,device,condition`
`transcript` is the exact prompt text; correct it if the speaker deviated (gold must match what was actually said).

## Run
`uv run --python 3.12 --with sie-sdk==0.11.1 ../../sie_validation.py X1 X1b`
Cost at catalogue price: 90 clips × ~5 s ≈ 7.5 min × $0.00276/min ≈ $0.02.

## What is measured
WER and CER per clip (transcription only), then the deterministic extractor runs on the reference and on the hypothesis,
so amount/date/ref accuracy measures what survives transcription. Extraction errors are not counted as ASR errors.
X1b also probes whether `options={"language": "hi"}` is accepted (undocumented in the pages read).
