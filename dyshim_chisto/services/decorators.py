from datetime import datetime, timedelta

import config


def cached(func):
    """Запоминает результат функции на несколько минут."""
    saved = {}

    def wrapper(*args):
        now = datetime.now()
        if args in saved:
            saved_time, saved_result = saved[args]
            if now - saved_time < timedelta(minutes=config.CACHE_MINUTES):
                return saved_result
        result = func(*args)
        if len(saved) >= 200:
            saved.clear()   #чтобы память не росла бесконечно
        saved[args] = (now, result)
        return result
    return wrapper
