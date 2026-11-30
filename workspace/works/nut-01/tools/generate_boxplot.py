"""Boxplot DeepSeek vs Big Pickle по ошибкам в калориях (MAE %).

Данные берутся из актуального прогона Big Pickle v2 (23 блюда):
out/metrics.json и out/metrics_bigpickle_v2.json. Невалидные ответы
учитываются как ошибка 100 %, поэтому у Big Pickle все точки на 100 %.

Запуск из корня репозитория:
    python workspace/works/nut-01/tools/generate_boxplot.py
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


deepseek = load("metrics.json")
bigpickle = load("metrics_bigpickle_v2.json")

deepseek_errors = [d["errors_percent"]["kcal"] for d in deepseek["dishes"]]
bigpickle_errors = [d["errors_percent"]["kcal"] for d in bigpickle["dishes"]]

fig, ax = plt.subplots(figsize=(10.24, 6.03))
data = [deepseek_errors, bigpickle_errors]
labels = ["DeepSeek V4.1 Flash Free", "Big Pickle"]
bp = ax.boxplot(data, tick_labels=labels, patch_artist=True, widths=0.5)

colors = ["#3498db", "#e74c3c"]
for patch, color in zip(bp["boxes"], colors):
    patch.set_facecolor(color)
    patch.set_alpha(0.7)

for i, d in enumerate(data):
    x = np.random.normal(i + 1, 0.04, size=len(d))
    ax.scatter(x, d, alpha=0.5, color="black", s=15)

ax.set_ylabel("Ошибка по калориям (MAE %)")
ax.set_title("Сравнение ошибок по калориям: DeepSeek vs Big Pickle")
ax.set_ylim(0, 106)
ax.grid(axis="y", linestyle="--", alpha=0.7)
ax.axhline(y=15, color="green", linestyle="--", label="Порог 15%")
ax.legend(loc="upper left")

plt.tight_layout()
out_path = REPORT_DIR / "boxplot.png"
plt.savefig(out_path, dpi=200)
print(f"Boxplot сохранён: {out_path}")
print(f"  DeepSeek: n={len(deepseek_errors)}, медиана {np.median(deepseek_errors):.2f} %")
print(f"  Big Pickle: n={len(bigpickle_errors)}, медиана {np.median(bigpickle_errors):.2f} %")
