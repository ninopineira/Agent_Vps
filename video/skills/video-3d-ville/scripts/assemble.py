"""Montage final : plans rendus + flash + sous-titres mot à mot INCRUSTÉS sur l'image + voix (+ musique).

Usage (dans le dossier de travail) : python assemble.py story.json sortie.mp4 [--music fond.mp3]
Entrées : shots/NN/####.jpg (scene3d.py), voice/NN.wav + voice/timing.json (tts.py).
Les sous-titres sont un fichier ASS (captions.ass) brûlé par libass : un mot à la fois, blanc, en minuscules,
fin contour + ombre portée douce, centré vers 61 % de la hauteur, avec un léger « pop » d'apparition.
Effets par plan ("fx") : flash (flash blanc d'entrée), bw (noir et blanc : flashback), fade_out (fondu au noir).
Un plan "split" (deux panneaux shots/NN/a et shots/NN/b) est posé sur un fond marron à liseré doré.
"""
import argparse
import json
import shutil
import subprocess
from pathlib import Path

SKILL = Path(__file__).resolve().parent.parent
W = Path.cwd()


def ass_time(t):
    t = max(t, 0)
    h, m = int(t // 3600), int(t % 3600 // 60)
    return f"{h}:{m:02d}:{t % 60:05.2f}"


def ass_color(hexc, alpha="00"):
    h = hexc.lstrip("#")
    return f"&H{alpha}{h[4:6]}{h[2:4]}{h[0:2]}".upper()


def captions(story, timing):
    cfg = {"size": 88, "y": 0.61, "color": "#FFFFFF", "outline": "#1a1a1a", "border": 3, "shadow": 5, "upper": False}
    cfg.update(story.get("captions", {}))
    y = int(1920 * cfg["y"])
    head = f"""[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
WrapStyle: 2
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: W,Montserrat ExtraBold,{cfg['size']},{ass_color(cfg['color'])},&H000000FF,{ass_color(cfg['outline'])},&H70000000,0,0,0,0,100,100,0,0,1,{cfg['border']},{cfg['shadow']},5,40,40,0,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    lines, lead = [], timing["lead"]
    for shot, tim in zip(story["shots"], timing["shots"]):
        if shot.get("captions") is False:
            continue
        end_shot = tim["start"] + tim["frames"] / timing["fps"]
        words = tim["words"]
        for k, (w, s, e) in enumerate(words):
            t0 = tim["start"] + lead + s
            t1 = tim["start"] + lead + (words[k + 1][1] if k + 1 < len(words) else e + 0.25)
            t1 = min(t1, end_shot)
            w = w.upper() if cfg["upper"] else w
            w = w.replace("\\", "").replace("{", "(").replace("}", ")")
            lines.append(f"Dialogue: 0,{ass_time(t0)},{ass_time(t1)},W,,0,0,0,,"
                         f"{{\\pos(540,{y})\\fscx86\\fscy86\\t(0,80,\\fscx100\\fscy100)}}{w}")
    return head + "\n".join(lines) + "\n"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("story")
    ap.add_argument("out")
    ap.add_argument("--music")
    a = ap.parse_args()
    story = json.loads(Path(a.story).read_text(encoding="utf-8"))
    timing = json.loads((W / "voice" / "timing.json").read_text(encoding="utf-8"))
    fps, lead, total = timing["fps"], timing["lead"], timing["total"]
    (W / "captions.ass").write_text(captions(story, timing), encoding="utf-8")
    fonts = W / "fonts"
    fonts.mkdir(exist_ok=True)
    for f in (SKILL / "assets" / "fonts").glob("*.ttf"):
        shutil.copy2(f, fonts / f.name)

    args = ["ffmpeg", "-y", "-loglevel", "error"]
    filters, vlabels = [], []
    n = len(story["shots"])
    k = 0  # numéro de l'entrée ffmpeg suivante
    for i, (shot, tim) in enumerate(zip(story["shots"], timing["shots"])):
        subs = ["a", "b"] if shot.get("split") else [""]
        ins = []
        for sub in subs:
            d = W / "shots" / f"{i:02d}" / sub
            frames = sorted(d.glob("*.jpg"))
            if len(frames) < tim["frames"]:
                raise SystemExit(f"plan {i:02d}{sub} : {len(frames)} images rendues sur {tim['frames']} (relancer le rendu)")
            args += ["-framerate", str(fps), "-start_number", frames[0].stem.lstrip("0") or "0",
                     "-i", (Path("shots") / f"{i:02d}" / sub / "%04d.jpg").as_posix()]
            ins.append(f"[{k}:v]trim=end_frame={tim['frames']},setpts=PTS-STARTPTS")
            k += 1
        if len(ins) == 2:
            dur = tim["frames"] / fps
            filters.append(ins[0] + f",scale=468:1768:flags=lanczos,pad=480:1780:6:6:color=0xd9a441[pa{i}]")
            filters.append(ins[1] + f",scale=468:1768:flags=lanczos,pad=480:1780:6:6:color=0xd9a441[pb{i}]")
            filters.append(f"color=c=0x5a3a22:s=1080x1920:r={fps}:d={dur:.3f}[bg{i}]")
            filters.append(f"[bg{i}][pa{i}]overlay=40:70[ov{i}]")
            f = f"[ov{i}][pb{i}]overlay=560:70,format=yuv420p"
        else:
            f = ins[0] + ",scale=1080:1920:flags=lanczos,format=yuv420p"
        fx = shot.get("fx", [])
        if "bw" in fx:
            f += ",hue=s=0"
        if "flash" in fx:
            f += ",fade=t=in:st=0:d=0.45:color=white"
        if "fade_out" in fx:
            f += f",fade=t=out:st={tim['frames'] / fps - 0.5:.3f}:d=0.5"
        filters.append(f + f"[s{i}]")
        vlabels.append(f"[s{i}]")
    filters.append("".join(vlabels) + f"concat=n={n}:v=1:a=0,ass=captions.ass:fontsdir=fonts[v]")

    alabels = []
    for i, tim in enumerate(timing["shots"]):
        args += ["-i", f"voice/{i:02d}.wav"]
        delay = int(round((tim["start"] + lead) * 1000))
        filters.append(f"[{k + i}:a]aresample=48000,adelay={delay}|{delay}[a{i}]")
        alabels.append(f"[a{i}]")
    if a.music:
        args += ["-stream_loop", "-1", "-i", a.music]
        filters.append(f"[{k + n}:a]aresample=48000,volume=0.08,atrim=0:{total:.3f},"
                       f"afade=t=out:st={max(total - 1.5, 0):.3f}:d=1.5[m]")
        alabels.append("[m]")
    filters.append("".join(alabels) + f"amix=inputs={len(alabels)}:normalize=0,apad=whole_dur={total:.3f},"
                   "loudnorm=I=-14:TP=-1.5:LRA=11[a]")
    args += ["-filter_complex", ";".join(filters), "-map", "[v]", "-map", "[a]", "-r", str(fps),
             "-c:v", "libx264", "-crf", "19", "-preset", "medium", "-pix_fmt", "yuv420p",
             "-c:a", "aac", "-b:a", "160k", "-ac", "2", "-t", f"{total:.3f}", "-movflags", "+faststart",
             str(Path(a.out).resolve())]
    subprocess.run(args, check=True, cwd=W)
    print("ok", a.out, f"({total:.1f} s)")


main()
