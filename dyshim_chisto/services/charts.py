from matplotlib.figure import Figure

import config
from services.air_quality import short_time


def draw_timeline(recent, forecast, file_path):
    """PM2.5 за прошлые часы и прогноз вперёд. True, если график нарисован."""
    rows = recent + forecast
    now_index = len(recent)   # на этом месте текущий час

    past_x, past_y = [], []
    future_x, future_y = [], []
    for i in range(len(rows)):
        value = rows[i]["pm2_5"]
        if value is None:
            continue
        if i <= now_index:
            past_x.append(i)
            past_y.append(value)
        if i >= now_index:
            future_x.append(i)
            future_y.append(value)
    if len(past_x) + len(future_x) < 3:
        return False

    top = max(past_y + future_y + [config.WHO_PM25_DAY]) * 1.1
    fig = Figure(figsize=(10, 4))
    ax = fig.subplots()
    ax.plot(past_x, past_y, label="Было")
    ax.plot(future_x, future_y, linestyle="--", label="Прогноз")
    ax.plot([now_index, now_index], [0, top], linestyle=":", color="gray",
            label="Сейчас")
    ax.plot([0, len(rows) - 1], [config.WHO_PM25_DAY] * 2, color="red",
            linestyle="--",
            label=f"Рекомендация ВОЗ (сутки): {config.WHO_PM25_DAY}")

    ticks = list(range(0, len(rows), 12))
    labels = []
    for i in ticks:
        labels.append(short_time(rows[i]["time"]))
    ax.set_xticks(ticks)
    ax.set_xticklabels(labels, rotation=45, ha="right")
    ax.set_ylim(0, top)
    ax.set_title("PM2.5: последние часы и прогноз")
    ax.set_xlabel("Время (местное)")
    ax.set_ylabel("PM2.5, мкг/м³")
    ax.grid()
    # легенда под графиком, чтобы не закрывала линии
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.4), ncol=2)

    fig.savefig(file_path, dpi=100, bbox_inches="tight")
    return True


def draw_compare(cards, file_path):
    """PM2.5 по городам. Карточки уже отсортированы. True, если нарисовано."""
    if len(cards) == 0:
        return False

    names = []
    values = []
    for card in cards:
        names.append(card["name"])
        values.append(card["pm2_5"])
    positions = list(range(len(names)))

    fig = Figure(figsize=(10, 4.5))
    ax = fig.subplots()
    ax.bar(positions, values, label="PM2.5 сейчас")
    ax.plot([-0.5, len(names) - 0.5], [config.WHO_PM25_DAY] * 2, color="red",
            linestyle="--",
            label=f"Рекомендация ВОЗ (сутки): {config.WHO_PM25_DAY}")
    ax.set_xticks(positions)
    ax.set_xticklabels(names, rotation=45, ha="right")
    ax.set_title("PM2.5 по городам (последние сохранённые замеры)")
    ax.set_xlabel("Город")
    ax.set_ylabel("PM2.5, мкг/м³")
    ax.grid(axis="y")
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.4), ncol=2)

    fig.savefig(file_path, dpi=100, bbox_inches="tight")
    return True
