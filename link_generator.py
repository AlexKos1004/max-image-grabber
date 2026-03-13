# -*- coding: utf-8 -*-
"""Генерация ссылок в формате oneme.ru."""

import random
from urllib.parse import urlencode

from config import BASE_URL, DEFAULT_FN, B64URL_ALPHABET, R_SUFFIX_LENGTH


def generate_random_prefix(length: int = 24) -> str:
    """Генерирует случайный префикс для параметра r (один раз за вызов)."""
    return "".join(random.choices(B64URL_ALPHABET, k=length))


def generate_r_param(prefix: str = "", suffix_length: int = R_SUFFIX_LENGTH) -> str:
    """Генерирует значение параметра r (base64url-подобная строка)."""
    suffix = "".join(random.choices(B64URL_ALPHABET, k=suffix_length))
    return prefix + suffix if prefix else suffix


def build_url(r_value: str, base_url: str = BASE_URL, fn: str = DEFAULT_FN) -> str:
    """Собирает полный URL из базового адреса, fn и r."""
    params = {"fn": fn, "r": r_value}
    return f"{base_url}?{urlencode(params)}"


def generate_links(
    count: int,
    r_prefix: str = "BTEFHNxXJjmuR0N2Fir9SuMMR",
    base_url: str = BASE_URL,
    fn: str = DEFAULT_FN,
    suffix_length: int = R_SUFFIX_LENGTH,
) -> list[str]:
    """
    Генерирует список уникальных ссылок.
    r_prefix — общий префикс для параметра r (как в примерах).
    """
    seen = set()
    links = []
    attempts = 0
    max_attempts = count * 100  # достаточно для уникальных ссылок
    while len(links) < count and attempts < max_attempts:
        attempts += 1
        r = generate_r_param(prefix=r_prefix, suffix_length=suffix_length)
        if r in seen:
            continue
        seen.add(r)
        links.append(build_url(r, base_url=base_url, fn=fn))
    return links
