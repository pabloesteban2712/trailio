import asyncio
import subprocess
import tempfile
import wave
from pathlib import Path

import edge_tts
import imageio_ffmpeg
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont, ImageOps
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
PUBLIC = ROOT / "frontend" / "public"
SITE = "https://trailio-one.vercel.app/"
VOICE = "es-ES-AlvaroNeural"
SIZE = (1280, 720)
DARK = (19, 52, 38)
CREAM = (246, 247, 241)
LIME = (199, 226, 154)
FONT = Path("C:/Windows/Fonts/segoeui.ttf")
BOLD = Path("C:/Windows/Fonts/segoeuib.ttf")
FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()

SCENES = [
    {
        "voice": "Trailio convierte el recorrido de tu próxima carrera en una estrategia clara, adaptada a tu ritmo.",
        "label": "TRAILIO",
        "title": "Corre el terreno.\nConoce tu ritmo.",
        "body": "Prepara tu próxima carrera con un plan claro.",
        "screen": "hero",
    },
    {
        "voice": "Carga el archivo GPX de la ruta. Si solo quieres probarlo, ya hay un recorrido de ejemplo listo.",
        "label": "01 / TU RECORRIDO",
        "title": "Empieza por la ruta.",
        "body": "El GPX aporta distancia, perfil y desnivel.",
        "screen": "form",
        "crop": (50, 210, 630, 625),
    },
    {
        "voice": "Añade la distancia y el tiempo de una carrera anterior. Así, la estimación parte de una referencia que realmente es tuya.",
        "label": "02 / TU REFERENCIA",
        "title": "Parte de tu ritmo real.",
        "body": "Una carrera anterior ayuda a adaptar la estimación a ti.",
        "screen": "form",
        "crop": (650, 210, 1230, 625),
    },
    {
        "voice": "Analizamos el perfil y el desnivel para proponerte ritmos orientativos tramo a tramo. Puedes anticipar las subidas y repartir mejor tu energía.",
        "label": "03 / TU ESTRATEGIA",
        "title": "Un plan, tramo a tramo.",
        "body": "Anticipa las subidas y reparte mejor el esfuerzo.",
        "screen": "results",
        "crop": (50, 202, 770, 660),
    },
    {
        "voice": "También puedes preguntar al asistente: consulta herramientas MCP para responder con datos de tu ruta. Y, mediante Open Meteo, ver el tiempo actual estimado en la salida.",
        "label": "04 / MÁS CONTEXTO",
        "title": "Pregunta a tu ruta.",
        "body": "IA con herramientas MCP y tiempo actual estimado en la salida.",
        "screen": None,
    },
    {
        "voice": "Llegas con un plan más claro. Recuerda que son estimaciones, no una predicción: ajusta siempre el esfuerzo al terreno y a cómo te encuentras.",
        "label": "TRAILIO",
        "title": "Llega con un plan\nmás claro.",
        "body": "Estimación orientativa, no predicción ni consejo de entrenamiento.",
        "screen": None,
    },
]


def font(size, bold=False):
    return ImageFont.truetype(str(BOLD if bold else FONT), size)


def lines(draw, text, x, y, max_width, size, color, spacing=14, bold=False):
    face = font(size, bold)
    for paragraph in text.split("\n"):
        words = paragraph.split()
        row = ""
        for word in words:
            candidate = (row + " " + word).strip()
            if row and draw.textbbox((0, 0), candidate, font=face)[2] > max_width:
                draw.text((x, y), row, font=face, fill=color)
                y += size + spacing
                row = word
            else:
                row = candidate
        if row:
            draw.text((x, y), row, font=face, fill=color)
            y += size + spacing
    return y


def base(index):
    image = Image.new("RGB", SIZE, DARK)
    draw = ImageDraw.Draw(image)
    draw.polygon([(0, 560), (330, 350), (600, 560)], fill=(25, 67, 47))
    draw.polygon([(380, 660), (870, 340), (1280, 640)], fill=(30, 75, 53))
    draw.text((70, 38), "trailio.", font=font(29, True), fill=CREAM)
    draw.text((1030, 45), f"CÓMO FUNCIONA  {index + 1:02d}/06", font=font(13, True), fill=LIME)
    draw.rounded_rectangle((70, 683, 1210, 688), radius=3, fill=(68, 96, 73))
    draw.rounded_rectangle((70, 683, 70 + (1140 * (index + 1) // 6), 688), radius=3, fill=LIME)
    return image


def screenshot_card(image, screenshot, crop):
    cropped = Image.open(screenshot).convert("RGB").crop(crop)
    framed = ImageOps.fit(cropped, (650, 435), method=Image.Resampling.LANCZOS)
    mask = Image.new("L", framed.size, 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, 649, 434), radius=20, fill=255)
    shadow = Image.new("RGBA", (680, 465), (0, 0, 0, 0))
    ImageDraw.Draw(shadow).rounded_rectangle((16, 16, 664, 449), radius=22, fill=(0, 0, 0, 90))
    shadow = shadow.filter(ImageFilter.GaussianBlur(12))
    image.paste(shadow, (545, 139), shadow)
    image.paste(framed, (560, 145), mask)
    draw = ImageDraw.Draw(image)
    draw.rounded_rectangle((559, 144, 1210, 580), radius=20, outline=(132, 170, 127), width=2)


def draw_tool_diagram(image):
    draw = ImageDraw.Draw(image)
    draw.rounded_rectangle((560, 145, 1210, 360), radius=20, fill=CREAM)
    draw.text((585, 168), "ASISTENTE DE CARRERA", font=font(13, True), fill=(85, 130, 77))
    draw.text((585, 202), "¿Dónde reservar energía?", font=font(27, True), fill=DARK)
    for x, label in [(585, "IA"), (760, "MCP"), (935, "DATOS GPX")]:
        draw.rounded_rectangle((x, 273, x + 150, 325), radius=12, fill=(220, 235, 206))
        draw.text((x + 22, 287), label, font=font(17, True), fill=DARK)
    draw.text((743, 285), "→", font=font(26, True), fill=(85, 130, 77))
    draw.text((918, 285), "→", font=font(26, True), fill=(85, 130, 77))
    draw.rounded_rectangle((560, 380, 1210, 580), radius=20, fill=CREAM)
    draw.text((585, 405), "HERRAMIENTA MCP EXTERNA", font=font(13, True), fill=(85, 130, 77))
    draw.text((585, 438), "Tiempo actual en la salida", font=font(25, True), fill=DARK)
    draw.text(
        (585, 490), "Vue → FastAPI → MCP → Open-Meteo", font=font(21, True), fill=(45, 102, 74)
    )
    draw.text(
        (585, 531),
        "Dato actual estimado, no pronóstico de carrera",
        font=font(15),
        fill=(103, 125, 104),
    )


def make_slides(build):
    slides = []
    for index, scene in enumerate(SCENES):
        image = base(index)
        if index == 0:
            background = Image.open(build / "hero.png").convert("RGB")
            background = ImageOps.fit(background, SIZE)
            background = background.filter(ImageFilter.GaussianBlur(17))
            background = ImageEnhance.Brightness(background).enhance(0.31)
            image.paste(background, (0, 0))
            veil = Image.new("RGBA", SIZE, (6, 31, 19, 100))
            image = Image.alpha_composite(image.convert("RGBA"), veil).convert("RGB")
        elif scene["screen"]:
            screenshot_card(image, build / (scene["screen"] + ".png"), scene["crop"])
        elif index == 4:
            draw_tool_diagram(image)
        draw = ImageDraw.Draw(image)
        if index == 5:
            draw.polygon(
                [
                    (0, 630),
                    (260, 420),
                    (430, 560),
                    (700, 260),
                    (980, 590),
                    (1190, 390),
                    (1280, 460),
                    (1280, 720),
                    (0, 720),
                ],
                fill=(67, 121, 82),
            )
            draw.polygon(
                [(0, 700), (350, 480), (590, 650), (880, 400), (1280, 670), (1280, 720)],
                fill=(121, 168, 102),
            )
        if index == 5:
            draw.rounded_rectangle((62, 495, 700, 590), radius=18, fill=DARK)
        draw.rounded_rectangle((70, 145, 280, 181), radius=18, fill=(80, 125, 75))
        draw.text((89, 154), scene["label"], font=font(14, True), fill=CREAM)
        title_size = 64 if index in (0, 5) else 47
        title_y = 225 if index in (0, 5) else 230
        lines(
            draw,
            scene["title"],
            70,
            title_y,
            680 if index in (0, 5) else 455,
            title_size,
            CREAM,
            spacing=14,
            bold=True,
        )
        body_y = 510 if index in (0, 5) else 450
        lines(
            draw,
            scene["body"],
            72,
            body_y,
            490 if index in (0, 5) else 450,
            24 if index in (0, 5) else 21,
            LIME,
            spacing=12,
        )
        path = build / f"slide-{index + 1}.png"
        image.save(path, optimize=True)
        slides.append(path)
    Image.open(slides[0]).save(PUBLIC / "como-funciona-poster.jpg", quality=85, optimize=True)
    return slides


def capture(build):
    chrome = next(
        (
            path
            for path in [
                Path("C:/Program Files/Google/Chrome/Application/chrome.exe"),
                Path("C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe"),
            ]
            if path.exists()
        ),
        None,
    )
    if chrome is None:
        raise RuntimeError("Hace falta Chrome o Edge para capturar la app")
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=True, executable_path=str(chrome))
        page = browser.new_page(viewport={"width": 1280, "height": 720}, device_scale_factor=1)
        page.goto(SITE, wait_until="networkidle", timeout=30000)
        page.locator("#results").wait_for(state="visible", timeout=30000)
        page.screenshot(path=str(build / "hero.png"))
        for name, anchor in [
            ("form", "#planificador"),
            ("results", "#results"),
        ]:
            page.locator(anchor).evaluate(
                "el => window.scrollTo({top: el.offsetTop-25, behavior: 'instant'})"
            )
            page.wait_for_timeout(500)
            page.screenshot(path=str(build / (name + ".png")))
        browser.close()


async def synthesize(build):
    for index, scene in enumerate(SCENES, 1):
        await edge_tts.Communicate(scene["voice"], VOICE, rate="-2%").save(
            str(build / f"voice-{index}.mp3")
        )


def timestamp(seconds):
    millis = round(seconds * 1000)
    hours, remain = divmod(millis, 3600000)
    minutes, remain = divmod(remain, 60000)
    secs, millis = divmod(remain, 1000)
    return f"{hours:02d}:{minutes:02d}:{secs:02d}.{millis:03d}"


def assemble_audio(build):
    sample_rate = 44100
    silence_before = bytes(round(0.35 * sample_rate) * 2)
    silence_after = bytes(round(0.5 * sample_rate) * 2)
    audio = bytearray()
    durations = []
    captions = ["WEBVTT", ""]
    for index, scene in enumerate(SCENES, 1):
        mp3 = build / f"voice-{index}.mp3"
        result = subprocess.run(
            [
                FFMPEG,
                "-hide_banner",
                "-loglevel",
                "error",
                "-i",
                str(mp3),
                "-f",
                "s16le",
                "-acodec",
                "pcm_s16le",
                "-ac",
                "1",
                "-ar",
                str(sample_rate),
                "-",
            ],
            capture_output=True,
            check=True,
        )
        voice = result.stdout
        start = len(audio) / (sample_rate * 2)
        audio.extend(silence_before)
        caption_start = len(audio) / (sample_rate * 2)
        audio.extend(voice)
        caption_end = len(audio) / (sample_rate * 2)
        audio.extend(silence_after)
        durations.append(len(audio) / (sample_rate * 2) - start)
        sentences = [
            part.strip().rstrip(".") + "." for part in scene["voice"].split(". ") if part.strip()
        ]
        weights = [len(sentence.split()) for sentence in sentences]
        current = caption_start
        cumulative = 0
        for sentence, weight in zip(sentences, weights):
            cumulative += weight
            end = caption_start + (caption_end - caption_start) * cumulative / sum(weights)
            captions += [f"{timestamp(current)} --> {timestamp(end)}", sentence, ""]
            current = end
    audio.extend(bytes(round(0.4 * sample_rate) * 2))
    durations[-1] += 0.4
    with wave.open(str(build / "narration.wav"), "wb") as output:
        output.setnchannels(1)
        output.setsampwidth(2)
        output.setframerate(sample_rate)
        output.writeframes(audio)
    (PUBLIC / "como-funciona.vtt").write_text("\n".join(captions), encoding="utf-8")
    return durations


def render_video(build, slides, durations):
    fade = 0.35
    command = [FFMPEG, "-hide_banner", "-loglevel", "error", "-y"]
    for index, (slide, duration) in enumerate(zip(slides, durations)):
        command += [
            "-loop",
            "1",
            "-framerate",
            "24",
            "-t",
            f"{duration + (fade if index < len(slides) - 1 else 0):.3f}",
            "-i",
            str(slide),
        ]
    command += ["-i", str(build / "narration.wav")]
    filters = [
        f"[{index}:v]format=yuv420p,setsar=1,setpts=PTS-STARTPTS[s{index}]"
        for index in range(len(slides))
    ]
    previous = "[s0]"
    offset = 0.0
    for index in range(1, len(slides)):
        offset += durations[index - 1]
        output = f"[v{index}]"
        filters.append(
            f"{previous}[s{index}]xfade=transition=fade:duration={fade}:offset={offset:.3f}{output}"
        )
        previous = output
    command += [
        "-filter_complex",
        ";".join(filters),
        "-map",
        previous,
        "-map",
        f"{len(slides)}:a",
        "-c:v",
        "libx264",
        "-preset",
        "medium",
        "-crf",
        "21",
        "-pix_fmt",
        "yuv420p",
        "-c:a",
        "aac",
        "-b:a",
        "128k",
        "-movflags",
        "+faststart",
        "-shortest",
        str(PUBLIC / "como-funciona.mp4"),
    ]
    subprocess.run(command, check=True)
    print("Scene durations:", [round(duration, 2) for duration in durations])
    print(
        "Video:",
        PUBLIC / "como-funciona.mp4",
        (PUBLIC / "como-funciona.mp4").stat().st_size,
        "bytes",
    )


def main():
    PUBLIC.mkdir(parents=True, exist_ok=True)
    build = Path(tempfile.mkdtemp(prefix="trailio-video-"))
    print("Working folder:", build)
    capture(build)
    asyncio.run(synthesize(build))
    slides = make_slides(build)
    durations = assemble_audio(build)
    render_video(build, slides, durations)


if __name__ == "__main__":
    main()
