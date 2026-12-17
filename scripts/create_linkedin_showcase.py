"""Create a silent PassIQ showcase from existing audited project assets."""

import subprocess
from pathlib import Path

import imageio_ffmpeg
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "reports" / "linkedin"
WORK = ROOT / ".run" / "linkedin-showcase"
W, H = 1280, 720
BG = "#0c2d28"
WHITE = "#f5faf7"
MUTED = "#b6cdc3"
ACCENT = "#f4ba29"
GREEN = "#5bceb0"


def font(size, bold=False):
    name = "arialbd.ttf" if bold else "arial.ttf"
    return ImageFont.truetype(str(Path("C:/Windows/Fonts") / name), size)


def base():
    image = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(image)
    d.text((64, 43), "PASSIQ  /  THE PASS THAT NEVER HAPPENED", font=font(19, True), fill=GREEN)
    d.line((64, 82, 1216, 82), fill="#3b6b5c", width=2)
    d.text((64, 675), "Data: StatsBomb Open Data  |  Data-based illustration, not match footage", font=font(16), fill=MUTED)
    return image, d


def lines(d, pos, text, size=42, color=WHITE, spacing=14, bold=False):
    d.multiline_text(pos, text, font=font(size, bold), fill=color, spacing=spacing)


def figure(image, filename, box):
    source = Image.open(ROOT / "reports" / "phase8" / filename).convert("RGB")
    source.thumbnail((box[2] - box[0], box[3] - box[1]), Image.Resampling.LANCZOS)
    image.paste(source, (box[0] + (box[2] - box[0] - source.width) // 2,
                         box[1] + (box[3] - box[1] - source.height) // 2))


def make_slides():
    WORK.mkdir(parents=True, exist_ok=True)
    OUT.mkdir(parents=True, exist_ok=True)
    slides = []

    im, d = base()
    lines(d, (72, 150), "What if the best pass\nwas never played?", 68, bold=True)
    lines(d, (76, 380), "Explore football decisions through\nStatsBomb 360 data and model estimates.", 31, MUTED)
    slides.append((im, 6))

    im, d = base()
    lines(d, (70, 125), "ONE MOMENT.\nMULTIPLE OPTIONS.", 49, bold=True)
    lines(d, (72, 310), "Wales vs England  |  93:19\nGrealish passes to Wilson.", 29, MUTED)
    lines(d, (72, 427), "PassIQ compares the recorded pass\nwith visible alternatives.", 26, WHITE)
    figure(im, "flagship_decision.png", (625, 140, 1210, 530))
    slides.append((im, 7))

    # The audited 12-second decision clip is inserted here.
    im, d = base()
    lines(d, (70, 132), "THE MODEL'S TOP OPTION", 48, bold=True)
    lines(d, (72, 235), "#1  Anonymous visible teammate", 35, ACCENT, bold=True)
    lines(d, (72, 295), "88.2% estimated completion", 28, MUTED)
    lines(d, (72, 390), "#2  Recorded pass to Wilson", 35, WHITE, bold=True)
    lines(d, (72, 450), "58.3% estimated completion", 28, MUTED)
    lines(d, (72, 556), "Ranking uses completion probability and positional threat.", 22, GREEN)
    slides.append((im, 8))

    im, d = base()
    lines(d, (70, 135), "HOW MUCH CAN WE TRUST IT?", 46, bold=True)
    lines(d, (72, 255), "64.5%", 82, ACCENT, bold=True)
    lines(d, (385, 269), "of ranked events kept the same leader\nunder the specified sensitivity checks.", 30, WHITE)
    lines(d, (72, 470), "The other 35.5% were inconclusive.", 34, MUTED)
    slides.append((im, 8))

    im, d = base()
    lines(d, (70, 133), "THE BIGGER PICTURE", 47, bold=True)
    lines(d, (72, 238), "57,330", 84, ACCENT, bold=True)
    lines(d, (72, 352), "of 68,515 recorded World Cup passes\nhad at least one rankable visible option.", 30, WHITE)
    lines(d, (72, 486), "That is 83.7% coverage.", 30, GREEN, bold=True)
    slides.append((im, 7))

    im, d = base()
    lines(d, (70, 135), "EXPLORE THE DECISION ROOM", 45, bold=True)
    lines(d, (72, 255), "Compare visible options.\nInspect uncertainty.\nExport the analysis.", 35, WHITE)
    lines(d, (72, 454), "Estimates use a single freeze frame.\nThey do not show what would have happened.", 25, MUTED)
    lines(d, (72, 570), "Find the live app and project link in the post.", 25, GREEN, bold=True)
    slides.append((im, 8))

    paths = []
    for index, (im, duration) in enumerate(slides):
        path = WORK / f"slide_{index:02}.png"
        im.save(path)
        paths.append((path, duration))
    return paths


def main():
    slides = make_slides()
    clip = ROOT / "reports/phase8/media/decision_cc31d4b4-80a2-4914-9dc4-bc618f6efc66_high_threat.mp4"
    cmd = [imageio_ffmpeg.get_ffmpeg_exe(), "-y"]
    inputs = []
    for index, (path, duration) in enumerate(slides):
        if index == 2:
            inputs.append(("video", clip, 12))
        inputs.append(("image", path, duration))
    for kind, path, duration in inputs:
        if kind == "image":
            cmd += ["-loop", "1", "-framerate", "24", "-t", str(duration)]
        cmd += ["-i", str(path)]
    filters = []
    for index, (_, _, duration) in enumerate(inputs):
        filters.append(f"[{index}:v]fps=24,scale=1280:720,setsar=1,format=yuv420p,trim=duration={duration},setpts=PTS-STARTPTS[v{index}]")
    filters.append("".join(f"[v{i}]" for i in range(len(inputs))) + f"concat=n={len(inputs)}:v=1:a=0[out]")
    cmd += ["-filter_complex", ";".join(filters), "-map", "[out]", "-an", "-c:v", "libx264", "-preset", "medium", "-crf", "20", "-movflags", "+faststart", str(OUT / "passiq_linkedin_silent_draft.mp4")]
    subprocess.run(cmd, check=True)
    print(OUT / "passiq_linkedin_silent_draft.mp4")


if __name__ == "__main__":
    main()
