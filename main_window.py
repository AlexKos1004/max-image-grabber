# -*- coding: utf-8 -*-
"""Главное окно приложения: генерация ссылок, загрузка, превью."""

import os
from pathlib import Path
from datetime import datetime

from PyQt5.QtCore import Qt, QThreadPool
from PyQt5.QtGui import QPixmap
from PyQt5.QtWidgets import (
    QMainWindow,
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QScrollArea,
    QFrame,
    QGridLayout,
    QGroupBox,
    QMessageBox,
    QProgressBar,
    QPlainTextEdit,
    QSplitter,
    QSizePolicy,
)

from config import BASE_URL, DEFAULT_FN, IMAGES_DIR, R_SUFFIX_LENGTH
from link_generator import generate_links, generate_random_prefix
from downloader import DownloadTask, DownloaderSignals, safe_filename_from_url

BATCH_SIZE = 100


def ensure_images_dir():
    Path(IMAGES_DIR).mkdir(parents=True, exist_ok=True)


class ThumbnailCard(QFrame):
    """Карточка только для успешно загруженного изображения (200)."""
    def __init__(self, image_path: str, parent=None):
        super().__init__(parent)
        self.setFrameStyle(QFrame.Box | QFrame.Raised)
        self.setMinimumSize(120, 140)
        self.setMaximumSize(160, 180)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(4, 4, 4, 4)
        self.thumb_label = QLabel()
        self.thumb_label.setAlignment(Qt.AlignCenter)
        self.thumb_label.setMinimumSize(100, 100)
        self.thumb_label.setMaximumSize(120, 120)
        self.thumb_label.setScaledContents(False)
        layout.addWidget(self.thumb_label)
        pix = QPixmap(image_path)
        if not pix.isNull():
            scaled = pix.scaled(100, 100, Qt.KeepAspectRatio, Qt.SmoothTransformation)
            self.thumb_label.setPixmap(scaled)
        self.thumb_label.setToolTip(os.path.basename(image_path))


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.thread_pool = QThreadPool.globalInstance()
        self.thread_pool.setMaxThreadCount(8)
        self.signals = DownloaderSignals()
        self.signals.finished.connect(self._on_download_finished)
        self.signals.error.connect(self._on_download_error)
        self.pending = 0
        self.done_count = 0
        self.fail_count = 0
        self.stopped = False
        self.total_success = 0
        self.total_fail = 0
        self.thumb_count = 0
        ensure_images_dir()
        self._build_ui()

    def _build_ui(self):
        self.setWindowTitle("MAX Image Grabber — генерация и загрузка изображений")
        self.setMinimumSize(700, 500)
        self.resize(900, 600)

        central = QWidget()
        self.setCentralWidget(central)
        layout = QVBoxLayout(central)

        # --- Группа генерации ссылок ---
        group_gen = QGroupBox("Генерация ссылок")
        gen_layout = QVBoxLayout(group_gen)
        row1 = QHBoxLayout()
        row1.addWidget(QLabel("Базовый URL:"))
        self.edit_base_url = QLineEdit()
        self.edit_base_url.setText(BASE_URL)
        self.edit_base_url.setPlaceholderText("https://i.oneme.ru/i")
        row1.addWidget(self.edit_base_url)
        gen_layout.addLayout(row1)

        row2 = QHBoxLayout()
        row2.addWidget(QLabel("Параметр fn:"))
        self.edit_fn = QLineEdit()
        self.edit_fn.setText(DEFAULT_FN)
        row2.addWidget(self.edit_fn)
        row2.addWidget(QLabel("Префикс r:"))
        self.edit_r_prefix = QLineEdit()
        self.edit_r_prefix.setText("BTEFHNxXJjmuR0N2Fir9SuMMR")
        self.edit_r_prefix.setPlaceholderText("Опционально")
        row2.addWidget(self.edit_r_prefix)
        self.btn_gen_prefix = QPushButton("Сгенерировать")
        self.btn_gen_prefix.clicked.connect(self._on_generate_prefix)
        row2.addWidget(self.btn_gen_prefix)
        gen_layout.addLayout(row2)

        btn_layout = QHBoxLayout()
        self.btn_start = QPushButton("Старт")
        self.btn_start.clicked.connect(self._start_downloads)
        btn_layout.addWidget(self.btn_start)
        self.btn_stop = QPushButton("Прервать")
        self.btn_stop.setEnabled(False)
        self.btn_stop.clicked.connect(self._stop_downloads)
        btn_layout.addWidget(self.btn_stop)
        gen_layout.addLayout(btn_layout)

        self.progress = QProgressBar()
        self.progress.setRange(0, BATCH_SIZE)
        self.progress.setValue(0)
        gen_layout.addWidget(self.progress)

        self.label_status = QLabel(
            "Нажмите «Старт» — будут генерироваться по 100 ссылок и загружаться до нажатия «Прервать»."
        )
        self.label_status.setMaximumHeight(40)
        gen_layout.addWidget(self.label_status)

        group_gen.setSizePolicy(
            group_gen.sizePolicy().horizontalPolicy(),
            QSizePolicy.Fixed,
        )
        layout.addWidget(group_gen)

        # --- Сетка изображений (только 200) + лог (растягиваются) ---
        splitter = QSplitter(Qt.Horizontal)
        group_preview = QGroupBox("Загруженные изображения (200 OK)")
        preview_layout = QVBoxLayout(group_preview)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        scroll.setVerticalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        self.preview_container = QWidget()
        self.preview_layout = QGridLayout(self.preview_container)
        self.preview_layout.setSpacing(8)
        scroll.setWidget(self.preview_container)
        preview_layout.addWidget(scroll)
        splitter.addWidget(group_preview)

        group_log = QGroupBox("Лог: ссылки и ответы сервера")
        log_layout = QVBoxLayout(group_log)
        self.log_text = QPlainTextEdit()
        self.log_text.setReadOnly(True)
        self.log_text.setMinimumWidth(320)
        self.log_text.setPlaceholderText("Здесь будут сгенерированные ссылки и ответы сервера…")
        log_layout.addWidget(self.log_text)
        splitter.addWidget(group_log)
        splitter.setSizes([500, 400])
        layout.addWidget(splitter, 1)

    def _on_generate_prefix(self):
        self.edit_r_prefix.setText(generate_random_prefix())

    def _start_downloads(self):
        self.stopped = False
        self.btn_start.setEnabled(False)
        self.btn_stop.setEnabled(True)
        self.total_success = 0
        self.total_fail = 0
        self.label_status.setText("Запуск… Генерируется по 100 ссылок, загрузка идёт до нажатия «Прервать».")
        self._run_batch()

    def _stop_downloads(self):
        self.stopped = True
        self.label_status.setText(
            f"Остановка после текущей пачки. Успешно: {self.total_success}, ошибок: {self.total_fail}."
        )

    def _run_batch(self):
        if self.stopped:
            self.btn_start.setEnabled(True)
            self.btn_stop.setEnabled(False)
            self.label_status.setText(
                f"Прервано. Всего успешно: {self.total_success}, ошибок: {self.total_fail}. Файлы: {IMAGES_DIR}"
            )
            return

        base = self.edit_base_url.text().strip() or BASE_URL
        fn = self.edit_fn.text().strip() or DEFAULT_FN
        prefix = self.edit_r_prefix.text().strip()

        links = generate_links(
            count=BATCH_SIZE,
            r_prefix=prefix,
            base_url=base,
            fn=fn,
            suffix_length=R_SUFFIX_LENGTH,
        )
        if not links:
            QMessageBox.warning(self, "Ошибка", "Не удалось сгенерировать ссылки.")
            self.btn_start.setEnabled(True)
            self.btn_stop.setEnabled(False)
            return

        self.pending = len(links)
        self.done_count = 0
        self.progress.setMaximum(self.pending)
        self.progress.setValue(0)
        self.label_status.setText(
            f"Пачка из {self.pending} ссылок. Успешно: {self.total_success}, ошибок: {self.total_fail}. "
            "Ожидание завершения пачки…"
        )

        for url in links:
            task = DownloadTask(url, self.signals)
            self.thread_pool.start(task)

    def _log(self, url: str, response: str):
        ts = datetime.now().strftime("%H:%M:%S")
        self.log_text.appendPlainText(f"[{ts}] {url}\n  → {response}\n")

    def _on_download_finished(self, url: str, status_code: int, content: bytes):
        self.done_count += 1
        self.progress.setValue(self.done_count)

        if status_code != 200 or not content:
            self.total_fail += 1
            self._log(url, f"HTTP {status_code}")
        else:
            self.total_success += 1
            self._log(url, "200 OK — сохранено")
            ensure_images_dir()
            filename = safe_filename_from_url(url)
            filepath = os.path.join(IMAGES_DIR, filename)
            base, ext = os.path.splitext(filepath)
            n = 0
            while os.path.exists(filepath):
                n += 1
                filepath = f"{base}_{n}{ext}"
            with open(filepath, "wb") as f:
                f.write(content)
            card = ThumbnailCard(filepath)
            row = self.thumb_count // 4
            col = self.thumb_count % 4
            self.preview_layout.addWidget(card, row, col)
            self.thumb_count += 1

        if self.done_count >= self.pending:
            self.label_status.setText(
                f"Пачка завершена. Успешно: {self.total_success}, ошибок: {self.total_fail}. "
                "Следующая пачка…"
            )
            self._run_batch()

    def _on_download_error(self, url: str, message: str):
        self.done_count += 1
        self.total_fail += 1
        self.progress.setValue(self.done_count)
        self._log(url, f"Ошибка: {message}")
        if self.done_count >= self.pending:
            self.label_status.setText(
                f"Пачка завершена. Успешно: {self.total_success}, ошибок: {self.total_fail}. Следующая пачка…"
            )
            self._run_batch()
