#!/usr/bin/env python3
"""Карточка «Результаты» для презентации: DeepSeek, MiMo и Big Pickle.

Повторяет оформление исходного скриншота (светлая карточка отчёта) и берёт
числа из out/metrics*.json, чтобы в презентации не было цифр, введённых руками.

Запуск из корня репозитория:
    python workspace/works/nut-01/tools/generate_results_card.py
"""

from __future__ import annotations

import json
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

BASE = Path(__file__).resolve().parent.parent
OUT_DIR = BASE / "out"
REPORT_DIR = BASE / "report"

W, H = 2048, 1365
X0, X1 = 56, 1992
TABLE_TOP = 350
HEADER_H = 100
ROW_H = 280
COL_EDGES = [56, 406, 771, 1237, 1568, 1992]

DARK = (17, 17, 17)
GREY = (51, 51, 51)
LINE = (74, 74, 74)
HEADER_BG = (242, 242, 242)
GREEN = (33, 160, 56)

FONT_DIR = Path(r"C:\Windows\Fonts")


def font(name: str, size: int) -> ImageFont.FreeTypeFont:
    path = FONT_DIR / name
    if not path.is_file():
        return ImageFont.load_default(size=size)
    return ImageFont.truetype(str(path), size)


def load(name: str) -> dict:
    return json.loads((OUT_DIR / name).read_text(encoding="utf-8"))


def fmt(value: float, digits: int = 2) -> str:
    return f"{value:.{digits}f}%"


DISPLAY_NAMES = {
    "DeepSeek": "DeepSeek V4.1 Flash Free",
    "MiMo": "MiMo V2.6 Flash",
    "BigPickle": "Big Pickle",
}


def display_name(raw: str) -> str:
    for prefix, name in DISPLAY_NAMES.items():
        if raw.startswith(prefix):
            return name
    return raw


def metrics_row(data: dict, sub: str, verdict: str | None) -> dict:
    summary = data["summary"]
    kcal = data["nutrients"]["kcal"]
    return {
        "model": display_name(data["meta"]["model"]),
        "valid": f"{summary['n_valid']}/{summary['n_dishes']}",
        "mae": fmt(kcal["mae_percent"]),
        "sub": sub,
        "match": fmt(summary["match_percent"]),
        "verdict": verdict,
    }


def model_lines(name: str) -> list[str]:
    if name.startswith("DeepSeek"):
        return ["DeepSeek V4.1", "Flash Free"]
    if name.startswith("MiMo"):
        return ["MiMo V2.6", "Flash"]
    return [name]


def center_text(draw, cx: int, y: int, text: str, fnt, fill=DARK) -> tuple:
    box = draw.textbbox((0, 0), text, font=fnt)
    width = box[2] - box[0]
    draw.text((cx - width / 2 - box[0], y), text, font=fnt, fill=fill)
    return box[2] - box[0], box[3] - box[1]


def check_mark(draw, cx: int, cy: int, r: int = 21) -> None:
    draw.ellipse((cx - r, cy - r, cx + r, cy + r), fill=GREEN)
    draw.line(
        [(cx - r * 0.45, cy + 0.02 * r), (cx - 0.1 * r, cy + 0.42 * r), (cx + 0.5 * r, cy - 0.38 * r)],
        fill=(255, 255, 255),
        width=max(4, int(r * 0.28)),
        joint="curve",
    )


def build_card(rows: list[dict]) -> Image.Image:
    img = Image.new("RGB", (W, H), "white")
    draw = ImageDraw.Draw(img)

    draw.text((X0, 40), "NUT-01", font=font("arial.ttf", 30), fill=GREY)
    draw.line([(X0, 100), (X1, 100)], fill=LINE, width=2)

    title_size = 160
    title_font = font("arialbd.ttf", title_size)
    while draw.textbbox((0, 0), "Результаты", font=title_font)[2] > 1200 and title_size > 60:
        title_size -= 2
        title_font = font("arialbd.ttf", title_size)
    center_text(draw, W // 2, 150, "Результаты", title_font, DARK)

    header_font = font("arial.ttf", 33)
    cell_font = font("arial.ttf", 40)
    number_font = font("arial.ttf", 44)
    sub_font = font("arial.ttf", 32)
    verdict_font = font("arial.ttf", 35)

    headers = ["Модель", "Успешных JSON", "MAE по калориям", "Match %", "Вывод"]

    draw.rectangle((X0, TABLE_TOP, X1, TABLE_TOP + HEADER_H), fill=HEADER_BG)
    for i, header in enumerate(headers):
        cx = (COL_EDGES[i] + COL_EDGES[i + 1]) // 2
        center_text(draw, cx, TABLE_TOP + 32, header, header_font, GREY)

    body_top = TABLE_TOP + HEADER_H
    for r, row in enumerate(rows):
        top = body_top + r * ROW_H
        cy = top + ROW_H // 2

        # модель: слева, до двух строк
        lines = model_lines(row["model"])
        if len(lines) == 1:
            draw.text((COL_EDGES[0] + 30, cy - 26), lines[0], font=cell_font, fill=DARK)
        else:
            draw.text((COL_EDGES[0] + 30, cy - 50), lines[0], font=cell_font, fill=DARK)
            draw.text((COL_EDGES[0] + 30, cy - 4), lines[1], font=cell_font, fill=DARK)

        center_text(draw, (COL_EDGES[1] + COL_EDGES[2]) // 2, cy - 24, row["valid"], number_font)

        mae_cx = (COL_EDGES[2] + COL_EDGES[3]) // 2
        center_text(draw, mae_cx, cy - 54, row["mae"], number_font)
        center_text(draw, mae_cx, cy + 8, row["sub"], sub_font)

        center_text(draw, (COL_EDGES[3] + COL_EDGES[4]) // 2, cy - 24, row["match"], number_font)

        verdict_cx = (COL_EDGES[4] + COL_EDGES[5]) // 2
        if row["verdict"] is None:
            center_text(draw, verdict_cx, cy - 21, "Не видит фото", verdict_font)
        else:
            center_text(draw, verdict_cx, cy - 54, "Работает", verdict_font)
            width, _ = center_text(draw, verdict_cx - 16, cy + 2, "(видит фото)", verdict_font)
            check_mark(draw, verdict_cx - 16 + width // 2 + 40, cy + 20, r=24)

    # сетка: внешняя рамка, горизонтальные линии, затем вертикальные
    bottom = body_top + len(rows) * ROW_H
    for y in [TABLE_TOP, body_top] + [body_top + r * ROW_H for r in range(1, len(rows) + 1)]:
        draw.line([(X0, y), (X1, y)], fill=LINE, width=2)
    for x in COL_EDGES:
        draw.line([(x, TABLE_TOP), (x, bottom)], fill=LINE, width=2)

    return img


def main() -> int:
    deepseek = load("metrics.json")
    mimo = load("metrics_mimo.json")
    bigpickle = load("metrics_bigpickle_v2.json")

    rows = [
        metrics_row(deepseek, "(порог ≤ 15% пройден)", "ok"),
        metrics_row(mimo, "(выше порога 15%)", "ok"),
        metrics_row(bigpickle, "(порог не пройден)", None),
    ]

    card = build_card(rows)
    out_path = REPORT_DIR / "results_card.jpg"
    card.save(out_path, quality=95, subsampling=0)
    print(f"Карточка сохранена: {out_path}")
    for row in rows:
        print(f"  {row['model']}: {row['valid']}, MAE {row['mae']}, Match {row['match']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
