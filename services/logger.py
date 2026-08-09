from loguru import logger
from services.config import config


logger.add(
    config.LOG_PATH,
    rotation="1 MB"
)


def get_logger():

    return logger