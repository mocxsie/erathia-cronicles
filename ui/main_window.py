from __future__ import annotations

import json
import sys
from pathlib import Path

from PySide6.QtCore import Qt, QThread, Signal
from PySide6.QtWidgets import (
    QApplication, QCheckBox, QComboBox, QFileDialog, QFormLayout, QHBoxLayout,
    QLabel, QLineEdit, QListWidget, QListWidgetItem, QMainWindow, QMessageBox,
    QPushButton, QSlider, QSplitter, QStatusBar, QTextEdit, QVBoxLayout, QWidget,
)

from core.delta import calculate_delta
from core.exporters import export_html, export_markdown
from llm.client import detect_ollama_models, generate_openai_compatible
from parser.saves import SaveEntry, discover_saves, parse_save

STYLES = {
    "Cantar de Gesta Épico": "Prosa solemne y arcaizante, centrada en honor, gloria y caballería.",
    "Crónica de Cancillería": "Tono histórico, objetivo y erudito, como los anales de un reino.",
    "Diario del Héroe": "Primera persona, íntima, atenta al cansancio de las marchas y al mando.",
    "Bardo Irónico": "Tono mordaz que magnifica las pifias tácticas y las derrotas humillantes.",
}


class GenerationThread(QThread):
    chapter = Signal(str)
    failed = Signal(str)
    done = Signal()

    def __init__(self, saves: list[SaveEntry], settings: dict):
        super().__init__()
        self.saves = saves
        self.settings = settings
        self.stop_requested = False
        self.pause_requested = False

    def run(self) -> None:
        memory = ""
        previous = None
        for index, entry in enumerate(self.saves, 1):
            while self.pause_requested and not self.stop_requested:
                self.msleep(150)
            if self.stop_requested:
                break
            try:
                snapshot = entry.snapshot or parse_save(entry.path)
                delta = calculate_delta(previous, snapshot)
                prompt = (
                    f"Título: {self.settings['title']}\nReino/jugador: {self.settings['realm']}\n"
                    f"Estilo: {self.settings['style']}\nDetalle {self.settings['detail']}/3. "
                    f"Enfoques: {self.settings['focus']}\nProtagonista solicitado: {self.settings['hero'] or 'elige el héroe de mayor nivel si los datos lo permiten'}\n\n"
                    f"Memoria de capítulos anteriores:\n{memory or '(inicio)'}\n\n"
                    f"Datos del guardado {index} ({entry.path.name}):\n"
                    f"{json.dumps(delta, ensure_ascii=False, indent=2)}\n\n"
                    "Redacta el capítulo correspondiente. No inventes hechos no presentes en los datos; "
                    "cuando falte información, narra con cautela. Termina con una breve actualización de memoria "
                    "marcada como 'MEMORIA:' para mantener continuidad."
                )
                result = generate_openai_compatible(
                    self.settings["url"], self.settings["model"], prompt, self.settings["api_key"]
                )
                self.chapter.emit(f"## Guardado {index}: {entry.path.stem}\n\n{result}\n")
                if "MEMORIA:" in result:
                    memory = result.rsplit("MEMORIA:", 1)[-1].strip()[-2000:]
                previous = snapshot
            except Exception as exc:  # Keep already generated chapters available.
                self.failed.emit(f"{entry.path.name}: {exc}")
                break
        self.done.emit()


class MainWindow(QMainWindow):
    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("Crónica de Erathia")
        self.resize(1440, 860)
        self.entries: list[SaveEntry] = []
        self.worker: GenerationThread | None = None
        self._build_ui()

    def _build_ui(self) -> None:
        self.setStyleSheet("""
            QMainWindow, QWidget { background: #17191d; color: #e8dfd0; }
            QLineEdit, QComboBox, QListWidget, QTextEdit { background: #22252b; color: #f0e9dc; border: 1px solid #44434a; padding: 6px; }
            QPushButton { background: #6e512f; color: #fff5e3; border: 0; padding: 8px 12px; }
            QPushButton:hover { background: #89673e; }
            QSlider::groove:horizontal { height: 5px; background: #555; }
            QSlider::handle:horizontal { background: #c99a58; width: 15px; margin: -5px 0; }
        """)
        split = QSplitter(Qt.Orientation.Horizontal)

        left = QWidget(); left_layout = QVBoxLayout(left)
        left_layout.addWidget(QLabel("ORIGEN Y LÍNEA TEMPORAL"))
        self.folder_label = QLabel("Selecciona la carpeta Games o la carpeta de guardados")
        self.folder_label.setWordWrap(True)
        left_layout.addWidget(self.folder_label)
        choose = QPushButton("Seleccionar carpeta de guardados")
        choose.clicked.connect(self.choose_folder)
        left_layout.addWidget(choose)
        self.save_list = QListWidget(); self.save_list.itemSelectionChanged.connect(self.inspect_selected)
        left_layout.addWidget(self.save_list, 1)
        inspect = QPushButton("Inspeccionar delta JSON")
        inspect.clicked.connect(self.inspect_selected)
        left_layout.addWidget(inspect)
        self.delta_view = QTextEdit(); self.delta_view.setReadOnly(True); self.delta_view.setMaximumHeight(150)
        left_layout.addWidget(self.delta_view)

        center = QWidget(); center_layout = QVBoxLayout(center)
        center_layout.addWidget(QLabel("PARÁMETROS DE LA CRÓNICA"))
        form = QFormLayout()
        self.style = QComboBox(); self.style.addItems(STYLES.keys())
        form.addRow("Estilo literario", self.style)
        self.detail = QSlider(Qt.Orientation.Horizontal); self.detail.setRange(1, 3); self.detail.setValue(2)
        self.detail_label = QLabel("2 · Estándar")
        self.detail.valueChanged.connect(lambda value: self.detail_label.setText({1:"1 · Breve", 2:"2 · Estándar", 3:"3 · Detallada"}[value]))
        detail_box = QWidget(); detail_layout = QHBoxLayout(detail_box); detail_layout.setContentsMargins(0,0,0,0)
        detail_layout.addWidget(self.detail); detail_layout.addWidget(self.detail_label)
        form.addRow("Granularidad", detail_box)
        self.war = QCheckBox("Épica bélica"); self.war.setChecked(True)
        self.realm_focus = QCheckBox("Gestión y feudo")
        self.arcane = QCheckBox("Arcano y reliquias")
        for checkbox in (self.war, self.realm_focus, self.arcane): form.addRow("Enfoque", checkbox)
        self.realm = QLineEdit("Erathia")
        self.title = QLineEdit("Crónica de Erathia")
        self.hero = QLineEdit(); self.hero.setPlaceholderText("Automático: héroe de mayor nivel")
        form.addRow("Reino / jugador", self.realm); form.addRow("Título", self.title); form.addRow("Héroe protagonista", self.hero)
        center_layout.addLayout(form)
        self.url = QLineEdit("http://localhost:11434/v1")
        self.model = QComboBox(); self.model.setEditable(True); self.model.addItem("")
        self.api_key = QLineEdit(); self.api_key.setEchoMode(QLineEdit.EchoMode.Password); self.api_key.setPlaceholderText("Opcional: API key")
        center_layout.addWidget(QLabel("Proveedor compatible con OpenAI / Ollama"))
        center_layout.addWidget(self.url)
        model_row = QHBoxLayout(); model_row.addWidget(self.model, 1)
        detect = QPushButton("Detectar modelos"); detect.clicked.connect(self.detect_models); model_row.addWidget(detect)
        center_layout.addLayout(model_row); center_layout.addWidget(self.api_key)
        center_layout.addStretch(1)
        self.generate_button = QPushButton("Generar crónica completa"); self.generate_button.clicked.connect(self.generate)
        center_layout.addWidget(self.generate_button)
        flow = QHBoxLayout()
        self.pause_button = QPushButton("Pausar"); self.pause_button.clicked.connect(self.toggle_pause)
        self.stop_button = QPushButton("Detener"); self.stop_button.clicked.connect(self.stop_generation)
        flow.addWidget(self.pause_button); flow.addWidget(self.stop_button); center_layout.addLayout(flow)

        right = QWidget(); right_layout = QVBoxLayout(right)
        right_layout.addWidget(QLabel("CRÓNICA · EDITABLE"))
        self.editor = QTextEdit(); self.editor.setPlaceholderText("Los capítulos generados aparecerán aquí. También puedes editar el texto directamente.")
        right_layout.addWidget(self.editor, 1)
        export_row = QHBoxLayout()
        md = QPushButton("Exportar Markdown"); md.clicked.connect(lambda: self.export("md"))
        html = QPushButton("Exportar HTML"); html.clicked.connect(lambda: self.export("html"))
        export_row.addWidget(md); export_row.addWidget(html); right_layout.addLayout(export_row)

        split.addWidget(left); split.addWidget(center); split.addWidget(right)
        split.setSizes([360, 390, 650])
        self.setCentralWidget(split)
        self.setStatusBar(QStatusBar()); self.statusBar().showMessage("Listo")

    def choose_folder(self) -> None:
        folder = QFileDialog.getExistingDirectory(self, "Seleccionar carpeta de guardados")
        if not folder: return
        self.folder_label.setText(folder)
        self.entries = discover_saves(folder)
        self.save_list.clear()
        for entry in self.entries:
            item = QListWidgetItem(entry.label); item.setCheckState(Qt.CheckState.Checked); self.save_list.addItem(item)
        self.statusBar().showMessage(f"{len(self.entries)} guardado(s) encontrados")

    def _selected_entries(self) -> list[SaveEntry]:
        return [entry for i, entry in enumerate(self.entries) if self.save_list.item(i).checkState() == Qt.CheckState.Checked]

    def inspect_selected(self) -> None:
        row = self.save_list.currentRow()
        if row < 0 or row >= len(self.entries): return
        entry = self.entries[row]
        try:
            if not entry.snapshot: entry.snapshot = parse_save(entry.path)
            previous = self.entries[row - 1].snapshot if row > 0 else None
            if row > 0 and previous is None:
                previous = parse_save(self.entries[row - 1].path)
                self.entries[row - 1].snapshot = previous
            self.delta_view.setPlainText(json.dumps(calculate_delta(previous, entry.snapshot), ensure_ascii=False, indent=2))
            entry.error = None
        except Exception as exc:
            entry.error = str(exc)
            self.delta_view.setPlainText(json.dumps({"error": str(exc), "file": entry.path.name}, ensure_ascii=False, indent=2))
            QMessageBox.warning(self, "No se pudo analizar", f"{entry.path.name}\n\n{exc}")

    def detect_models(self) -> None:
        try:
            models = detect_ollama_models(self.url.text().strip())
            self.model.clear(); self.model.addItems(models)
            self.statusBar().showMessage(f"{len(models)} modelo(s) detectados")
        except Exception as exc:
            QMessageBox.warning(self, "No se detectaron modelos", str(exc))

    def generate(self) -> None:
        saves = self._selected_entries()
        if not saves:
            QMessageBox.information(self, "Sin guardados", "Selecciona una carpeta y marca los guardados que quieras incluir.")
            return
        if not self.model.currentText().strip():
            QMessageBox.information(self, "Falta el modelo", "Escribe o detecta el nombre del modelo que vas a usar.")
            return
        settings = {
            "title": self.title.text().strip(), "realm": self.realm.text().strip(),
            "hero": self.hero.text().strip(),
            "style": STYLES[self.style.currentText()], "detail": self.detail.value(),
            "focus": ", ".join(label for checked, label in ((self.war.isChecked(), "épica bélica"), (self.realm_focus.isChecked(), "gestión y feudo"), (self.arcane.isChecked(), "arcano y reliquias")) if checked) or "equilibrado",
            "url": self.url.text().strip(), "model": self.model.currentText().strip(), "api_key": self.api_key.text(),
        }
        self.worker = GenerationThread(saves, settings)
        self.worker.chapter.connect(lambda text: self.editor.append(text))
        self.worker.failed.connect(lambda message: QMessageBox.warning(self, "Generación interrumpida", message + "\n\nEl texto ya generado sigue disponible para guardar."))
        self.worker.done.connect(lambda: self.statusBar().showMessage("Generación terminada"))
        self.worker.start(); self.statusBar().showMessage("Generando capítulo a capítulo…")

    def toggle_pause(self) -> None:
        if self.worker and self.worker.isRunning():
            self.worker.pause_requested = not self.worker.pause_requested
            self.pause_button.setText("Reanudar" if self.worker.pause_requested else "Pausar")

    def stop_generation(self) -> None:
        if self.worker and self.worker.isRunning(): self.worker.stop_requested = True

    def export(self, kind: str) -> None:
        suffix = ".md" if kind == "md" else ".html"
        path, _ = QFileDialog.getSaveFileName(self, "Exportar crónica", self.title.text().replace(" ", "_") + suffix, f"Archivo {suffix}")
        if not path: return
        try:
            if kind == "md": export_markdown(path, self.title.text(), self.editor.toPlainText())
            else: export_html(path, self.title.text(), self.editor.toPlainText())
            self.statusBar().showMessage(f"Exportado: {path}")
        except OSError as exc:
            QMessageBox.critical(self, "Error al exportar", str(exc))


def run() -> int:
    app = QApplication(sys.argv)
    window = MainWindow(); window.show()
    return app.exec()
