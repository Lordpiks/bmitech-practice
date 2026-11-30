"""Сравнительный boxplot трёх моделей по калориям (MAE %).

Строит распределение ошибок по калориям для DeepSeek, MiMo и Big Pickle
по данным out/metrics.json, out/metrics_mimo.json и out/metrics_bigpickle_v2.json.
Оформление повторяет generate_boxplot_mimo.py, чтобы графики в презентации
выглядели одинаково.

Запуск из корня репозитория:
    python workspace/works/nut-01/tools/generate_boxplot_three.py
"""

import json
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

BASE = Path(__file__).resolve().parent.parent
OUT_DIR = BASE / "out"
REPORT_DIR = BASE / "report"


def load(name: str) -> dict:
    with open(OUT_DIR / name, "r", encoding="utf-8") as f:
        return json.load(f)


def kcal_errors(data: dict) -> list[float]:
    return [d["errors_percent"]["kcal"] for d in data["dishes"]]


models = [
    ("DeepSeek V4.1 Flash Free", load("metrics.json"), "#3498db"),
    ("MiMo V2.6 Flash", load("metrics_mimo.json"), "#e74c3c"),
    ("Big Pickle", load("metrics_bigpickle_v2.json"), "#7f8c8d"),
]

data = [kcal_errors(item[1]) for item in models]
labels = []
for (name, _, _), values in zip(models, data):
    median = f"{np.median(values):.1f}".replace(".", ",")
    labels.append(f"{name}\nмедиана {median} %")
colors = [item[2] for item in models]

fig, ax = plt.subplots(figsize=(10.24, 6.03))
bp = ax.boxplot(data, tick_labels=labels, patch_artist=True, widths=0.5)

for patch, color in zip(bp["boxes"], colors):
    patch.set_facecolor(color)
    patch.set_alpha(0.7)

for i, d in enumerate(data):
    x = np.random.normal(i + 1, 0.04, size=len(d))
    ax.scatter(x, d, alpha=0.5, color="black", s=15)

ax.set_ylabel("Ошибка по калориям (MAE %)")
ax.set_title("Сравнение ошибок по калориям: три модели")
ax.set_ylim(0, 106)
ax.grid(axis="y", linestyle="--", alpha=0.7)
ax.axhline(y=15, color="green", linestyle="--", label="Порог 15%")
ax.legend(loc="upper left")

bigpickle = models[2][1]
fig.text(
    0.99,
    0.015,
    f"Big Pickle: {bigpickle['summary']['n_valid']} из {bigpickle['summary']['n_dishes']} "
    "ответов — валидный JSON, невалидные считаются как ошибка 100 %",
    ha="right",
    va="bottom",
    fontsize=10,
    color="dimgray",
)

plt.tight_layout(rect=(0, 0.03, 1, 1))
out_path = REPORT_DIR / "boxplot_three.png"
plt.savefig(out_path, dpi=200)
print(f"Boxplot сохранён: {out_path}")
for (name, _, _), values in zip(models, data):
    print(f"  {name}: n={len(values)}, медиана {np.median(values):.2f} %")
