from fastapi.templating import Jinja2Templates

import config

templates = Jinja2Templates(directory=str(config.BASE_DIR / "templates"))


def get_message(code):
    if code in config.MESSAGES:
        text, color = config.MESSAGES[code]
        return {"text": text, "color": color}
    return None
