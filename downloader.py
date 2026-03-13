# -*- coding: utf-8 -*-
"""Многопоточная загрузка изображений по URL."""

import os
import re
from urllib.parse import urlparse

import requests
from PyQt5.QtCore import QObject, pyqtSignal, QRunnable, QThreadPool


class DownloaderSignals(QObject):
    """Сигналы для передачи результата загрузки в главный поток."""
    finished = pyqtSignal(str, int, bytes)  # url, status_code, content
    error = pyqtSignal(str, str)  # url, error_message


class DownloadTask(QRunnable):
    """Задача загрузки одного URL в потоке."""

    def __init__(self, url: str, signals: DownloaderSignals, timeout: int = 15):
        super().__init__()
        self.url = url
        self.signals = signals
        self.timeout = timeout

    def run(self):
        try:
            resp = requests.get(
                self.url,
                timeout=self.timeout,
                stream=True,
                headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"}
            )
            if resp.status_code == 200:
                content = resp.content
                self.signals.finished.emit(self.url, resp.status_code, content)
            else:
                self.signals.finished.emit(self.url, resp.status_code, b"")
        except Exception as e:
            self.signals.error.emit(self.url, str(e))


def safe_filename_from_url(url: str) -> str:
    """Генерирует безопасное имя файла из URL (по параметру r или хэш)."""
    parsed = urlparse(url)
    params = parsed.query
    match = re.search(r"[?&]r=([^&]+)", url)
    if match:
        r_val = match.group(1)
        # Оставляем только буквы, цифры, подчёркивание
        safe = re.sub(r"[^\w\-]", "_", r_val)[:80]
        return safe + ".jpg"
    return str(hash(url) % (2 ** 32)) + ".jpg"
