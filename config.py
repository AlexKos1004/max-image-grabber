# -*- coding: utf-8 -*-
"""Конфигурация приложения."""

import os

# Базовый URL для генерации ссылок
BASE_URL = "https://i.oneme.ru/i"
DEFAULT_FN = "w_1440"

# Папка для сохранения изображений (рядом с исполняемым файлом)
APP_DIR = os.path.dirname(os.path.abspath(__file__))
IMAGES_DIR = os.path.join(APP_DIR, "downloaded_images")

# Длина случайной части параметра r (base64url)
R_SUFFIX_LENGTH = 48

# Кодировка для параметра r (base64url: A-Za-z0-9_-)
B64URL_ALPHABET = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789-_"
