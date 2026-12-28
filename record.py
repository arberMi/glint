"""Render a scene to a GIF or video file."""
import shutil
import subprocess
import sys
from pathlib import Path

import engine

FONTS = ["JetBrains Mono Nerd Font", "JetBrains Mono", "monospace"]


def find_font(wanted):
    if wanted and Path(wanted).is_file():
        return wanted
    for name in [wanted] if wanted else FONTS:
        found = subprocess.run(["fc-match", "-f", "%{family}\n%{file}", name], capture_output=True, text=True).stdout
        family, _, path = found.partition("\n")
        if name == "monospace" or name.replace(" ", "").lower() in family.replace(" ", "").lower():
            return path
    sys.exit(f"glint: font not found: {wanted}")


class Painter:
    """Turns a canvas into RGB frames."""

    def __init__(self, w, h, font, size):
        from PIL import Image, ImageDraw, ImageFont
        self.Image, self.w, self.h = Image, w, h
        face = ImageFont.truetype(font, size)
        ascent, descent = face.getmetrics()
        self.cw, self.lh = round(face.getlength("M")), ascent + descent
        self.size = (w * self.cw, h * self.lh)
        self.glyphs = {" ": None}

        def glyph(ch):
            image = Image.new("L", (self.cw, self.lh))
            ImageDraw.Draw(image).text((0, 0), ch, font=face, fill=255)
            return image

        self.glyph = glyph

    def __call__(self, canvas, grade):
        layers = []
        for colors in (canvas.fg, canvas.bg):
            seen, flat = {}, bytearray()
            for c in colors:
                if c not in seen:
                    seen[c] = bytes(max(0, min(255, int(v))) for v in (grade(c) if grade else c))
                flat += seen[c]
            small = self.Image.frombytes("RGB", (self.w, self.h), bytes(flat))
            layers.append(small.resize(self.size, self.Image.Resampling.NEAREST))
        mask = self.Image.new("L", self.size)
        for i, ch in enumerate(canvas.ch):
            if ch not in self.glyphs:
                self.glyphs[ch] = self.glyph(ch)
            if self.glyphs[ch]:
                mask.paste(self.glyphs[ch], (i % self.w * self.cw, i // self.w * self.lh))
        return self.Image.composite(*layers, mask).tobytes()


def record(scene_class, name, path, size, seconds, fps, speed, grade, font, font_size):
    if not shutil.which("ffmpeg"):
        sys.exit("glint: recording needs ffmpeg installed")
    try:
        painter = Painter(*size, find_font(font), font_size)
    except ImportError:
        sys.exit("glint: recording needs Pillow (python-pillow on Arch)")
    if path is None:  # never overwrite an earlier recording
        path, n = Path(f"glint-{name}.mp4"), 2
        while path.exists():
            path, n = Path(f"glint-{name}-{n}.mp4"), n + 1
    elif path.exists():
        sys.exit(f"glint: {path} already exists")
    if path.suffix == ".gif":
        output = ["-filter_complex", "split[a][b];[a]palettegen=stats_mode=diff[p];[b][p]paletteuse=dither=none", "-loop", "0"]
    elif path.suffix == ".mp4":
        output = ["-vf", "pad=ceil(iw/2)*2:ceil(ih/2)*2", "-c:v", "libx264", "-crf", "18", "-pix_fmt", "yuv420p",
                  "-movflags", "+faststart"]
    else:
        sys.exit("glint: the file name must end in .mp4 or .gif")

    canvas, scene = engine.Canvas(*size), scene_class(*size)
    frames = max(1, round(seconds * fps))
    encoder = subprocess.Popen(
        ["ffmpeg", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "{}x{}".format(*painter.size),
         "-r", str(fps), "-i", "-", *output, "-n", str(path)], stdin=subprocess.PIPE)
    try:
        for n in range(frames):
            scene.draw(canvas, n / fps * speed)
            encoder.stdin.write(painter(canvas, grade))
            if sys.stderr.isatty():
                print(f"\rrecording {path}: {(n + 1) * 100 // frames}%", end="", file=sys.stderr, flush=True)
        encoder.stdin.close()
    except BrokenPipeError:
        pass
    except KeyboardInterrupt:
        encoder.kill()
        encoder.wait()
        path.unlink(missing_ok=True)
        sys.exit("\nglint: recording cancelled")
    if sys.stderr.isatty():
        print(file=sys.stderr)
    if encoder.wait():
        sys.exit("glint: ffmpeg could not write the file")
    print(f"saved {path} ({path.stat().st_size / 1e6:.1f} MB, {seconds:g}s)")
