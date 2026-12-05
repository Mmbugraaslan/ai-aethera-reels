"""
Aethera AI · PRO_REAL breakdown reel with Bosnian voiceover + procedural music.

    python3 pro_real/aethera_reel.py r11_kafic_3d            # renders must exist in pro_real/renders/<key>
    python3 pro_real/aethera_reel.py r11_kafic_3d --renders /some/dir --out videos/r11_kafic_3d.mp4

The ElevenLabs take is split at its three paragraph pauses into
hook | steps narration | claim | CTA and each part is placed on its segment
of the breakdown timeline (intro, how+steps, to_here, ending).
"""
import argparse
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)

INTRO, HOW, TO_HERE = 3.0, 1.3, 1.4
MIN_STEP, MIN_CLAIM, MIN_END = 1.2, 2.0, 3.4


def dur(path):
    out = subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                                   "-of", "csv=p=0", path])
    return float(out)


def labels(cfg):
    return {
        "steps": [["model", "prave forme"],
                  ["osnovna boja", "jedna ravna boja"],
                  ["tekstura", "kaldrma, mrlje, prljavština"],
                  ["sjenčenje", "mokro, sjajno ili mat"],
                  ["svjetlo", cfg["light"]],
                  ["magla", "sad vidiš svjetlo"],
                  ["kiša", "kapi, prskanje, krugovi"],
                  ["post-produkcija", "sjaj, kontrast, zrno"]],
        "got_from": "krenuli smo", "here_from": "ODAVDE", "to": "stigli smo", "here": "OVDJE",
        "how": "Kako?", "n_steps": "8 koraka",
        "claim": ["0 preuzetih modela", "samo kod + AI", "Aethera AI · od nule"],
        "badge": "Aethera AI", "badge_sub": "kod + AI · bez kamere",
        "cta": ["Recite nam šta", "želite izgraditi."],
        "cta_button": "Pišite nam u DM",
        "cta_sub": "@ai.aethera · bez cjenovnika, sve od nule",
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("key")
    ap.add_argument("--renders", default="")
    ap.add_argument("--out", default="")
    ap.add_argument("--size", default="1080x1920")
    args = ap.parse_args()

    cfg = json.load(open(os.path.join(HERE, "reels3d.json")))[args.key]
    renders = args.renders or os.path.join(HERE, "renders", args.key)
    out = args.out or os.path.join(ROOT, "videos", f"{args.key}.mp4")
    work = os.path.join(HERE, "out", args.key)
    os.makedirs(work, exist_ok=True)

    vo = os.path.join(HERE, cfg["vo"])
    total_vo = dur(vo)
    c = [0.0] + cfg["cuts"] + [total_vo]
    parts = []
    for i in range(4):
        p = os.path.join(work, f"vo_part{i}.wav")
        a, b = c[i], c[i + 1]
        subprocess.check_call(["ffmpeg", "-y", "-loglevel", "error", "-i", vo, "-af",
                               f"atrim={a:.3f}:{b:.3f},asetpts=PTS-STARTPTS,afade=t=in:d=0.015",
                               "-ar", "44100", "-ac", "1", p])
        parts.append((p, dur(p)))
    hook, steps, claim, cta = parts

    # timeline
    step_start = INTRO
    steps_at = max(INTRO + 0.05, 0.25 + hook[1] + 0.25)
    step_dur = max(MIN_STEP, (steps_at + steps[1] + 0.3 - (INTRO + HOW)) / 8)
    to_here = INTRO + HOW + 8 * step_dur
    claim_at = to_here + 0.25
    claim_seg = to_here + TO_HERE
    end_start = max(claim_seg + MIN_CLAIM, claim_at + claim[1] + 0.35)
    claim_dur = end_start - claim_seg
    end_dur = max(MIN_END, cta[1] + 1.0)
    total = end_start + end_dur
    placements = [(hook[0], 0.25), (steps[0], steps_at), (claim[0], claim_at),
                  (cta[0], end_start + 0.2)]
    print(f"[{args.key}] step {step_dur:.2f}s claim {claim_dur:.2f}s end {end_dur:.2f}s "
          f"total {total:.2f}s")

    # music: whooshes on every wipe / segment change, impact at the CTA
    cuts = [INTRO, INTRO + HOW] + [INTRO + HOW + k * step_dur for k in range(1, 8)] + \
           [to_here, claim_seg]
    music = os.path.join(work, "music.wav")
    subprocess.check_call([sys.executable, os.path.join(ROOT, "gen_audio.py"), music,
                           f"{total:.2f}", ",".join(f"{x:.2f}" for x in cuts),
                           f"{end_start:.2f}", str(cfg["seed"])])
    inputs = ["-i", music]
    fc = "[0:a]volume=0.30[m];"
    for i, (p, at) in enumerate(placements):
        inputs += ["-i", p]
        ms = int(at * 1000)
        fc += (f"[{i + 1}:a]adelay={ms}|{ms},highpass=f=70,"
               f"acompressor=threshold=-20dB:ratio=3:attack=5:release=120[v{i}];")
    fc += "[m]" + "".join(f"[v{i}]" for i in range(4)) + \
          "amix=inputs=5:duration=first:normalize=0,loudnorm=I=-14:TP=-1.5:LRA=11[a]"
    mix = os.path.join(work, "mix.wav")
    subprocess.check_call(["ffmpeg", "-y", "-loglevel", "error", *inputs, "-filter_complex", fc,
                           "-map", "[a]", "-ar", "44100", mix])

    lab = os.path.join(work, "labels.json")
    json.dump(labels(cfg), open(lab, "w"), ensure_ascii=False, indent=1)
    subprocess.check_call([sys.executable, os.path.join(HERE, "scripts", "make_reel.py"),
                           "--renders", renders, "--out", out, "--lang", "bs", "--labels", lab,
                           "--size", args.size, "--step-dur", f"{step_dur:.3f}",
                           "--claim-dur", f"{claim_dur:.3f}", "--end-dur", f"{end_dur:.3f}",
                           "--watermark", "ai.aethera", "--music", mix])
    subprocess.check_call([sys.executable, os.path.join(HERE, "scripts", "make_reel.py"),
                           "--renders", renders, "--lang", "bs", "--labels", lab,
                           "--grid", os.path.join(work, "steps_grid.jpg"), "--grid-only"])


if __name__ == "__main__":
    main()
