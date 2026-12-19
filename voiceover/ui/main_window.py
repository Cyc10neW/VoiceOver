from __future__ import annotations
import sys
from PySide6.QtCore import Qt, QTimer
from PySide6.QtWidgets import (QApplication, QComboBox, QFrame, QHBoxLayout, QLabel,
    QListWidget, QMainWindow, QMessageBox, QPushButton, QSlider, QStackedWidget,
    QVBoxLayout, QWidget, QInputDialog, QFileDialog)
from voiceover.audio import AudioEngine
from voiceover.models import ProfileStore

STYLE = """
QMainWindow, QWidget { background: #0b1020; color: #f4f5ff; font-family: Segoe UI; font-size: 10pt; }
QFrame#panel { background: #141b32; border: 1px solid #293456; border-radius: 14px; }
QPushButton { background: #4338ca; color: white; border: 0; border-radius: 9px; padding: 10px 14px; }
QPushButton:hover { background: #6366f1; }
QComboBox, QListWidget { background: #10182d; color: #f4f5ff; border: 1px solid #344064; border-radius: 8px; padding: 8px; }
QLabel#muted { color: #aab5d4; font-size: 9pt; }
QLabel#heading { font-size: 18pt; font-weight: 600; }
"""

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("VoiceOver")
        self.resize(1100, 720)
        self.store, self.engine = ProfileStore(), AudioEngine()
        self.root = QWidget(); self.setCentralWidget(self.root)
        layout = QHBoxLayout(self.root); layout.setContentsMargins(18,18,18,18); layout.setSpacing(16)
        self.nav = QVBoxLayout(); layout.addLayout(self.nav, 1)
        logo = QLabel("VoiceOver"); logo.setObjectName("heading"); self.nav.addWidget(logo)
        self.pages = QStackedWidget(); layout.addWidget(self.pages, 4)
        for label, builder in [("Dashboard", self.dashboard_page), ("Voice Models", self.models_page), ("Audio Settings", self.audio_page), ("Settings", self.settings_page), ("Recording Studio", self.recording_page)]:
            button = QPushButton(label); button.clicked.connect(lambda checked=False, i=self.pages.count(): self.pages.setCurrentIndex(i)); self.nav.addWidget(button)
            self.pages.addWidget(builder())
        self.nav.addStretch()
        self.status = QLabel("Microphone not started"); self.status.setObjectName("muted"); self.nav.addWidget(self.status)
        self.refresh_profiles(); self.refresh_devices()
        self.timer = QTimer(self); self.timer.timeout.connect(self.refresh_status); self.timer.start(1000)

    def panel(self, title, description):
        frame = QFrame(); frame.setObjectName("panel"); box = QVBoxLayout(frame); box.setContentsMargins(20,18,20,18)
        h = QLabel(title); h.setObjectName("heading"); box.addWidget(h)
        d = QLabel(description); d.setObjectName("muted"); d.setWordWrap(True); box.addWidget(d)
        return frame, box

    def dashboard_page(self):
        w = QWidget(); box = QVBoxLayout(w); box.setSpacing(16)
        p, b = self.panel("Welcome to VoiceOver", "Choose a voice, select your microphone, and turn on audio monitoring. The starter version passes your voice through; AI conversion needs a compatible model engine.")
        b.addWidget(QLabel("Your current voice: Default (No Model)")); self.dashboard_toggle = QPushButton("Start microphone audio"); self.dashboard_toggle.clicked.connect(self.toggle_audio); b.addWidget(self.dashboard_toggle)
        box.addWidget(p); box.addStretch(); return w

    def models_page(self):
        w = QWidget(); box = QVBoxLayout(w); p,b=self.panel("Voice Models", "Your custom voices appear here. No ready-made voices are included.")
        self.profile_list = QListWidget(); b.addWidget(self.profile_list)
        row=QHBoxLayout(); create=QPushButton("Create voice profile"); create.clicked.connect(self.create_profile); imp=QPushButton("Import model file"); imp.clicked.connect(self.import_model); activate=QPushButton("Use selected voice"); activate.clicked.connect(self.activate_profile); delete=QPushButton("Delete profile"); delete.clicked.connect(self.delete_profile)
        for x in (create,imp,activate,delete): row.addWidget(x)
        b.addLayout(row); box.addWidget(p); box.addStretch(); return w

    def audio_page(self):
        w=QWidget(); box=QVBoxLayout(w); p,b=self.panel("Audio Settings", "These options are saved with your selected voice. Some settings take effect when an AI engine is connected.")
        b.addWidget(QLabel("Voice volume")); self.volume=QSlider(Qt.Horizontal); self.volume.setRange(0,200); self.volume.setValue(100); b.addWidget(self.volume)
        b.addWidget(QLabel("Noise reduction")); b.addWidget(QLabel("Reduces steady background sounds. This starter build does not yet include AI noise removal."))
        b.addWidget(QLabel("Processing mode")); self.mode=QComboBox(); self.mode.addItems(["Low Delay", "Balanced", "High Quality"]); b.addWidget(self.mode)
        save=QPushButton("Save audio settings"); save.clicked.connect(self.save_settings); b.addWidget(save); box.addWidget(p); box.addStretch(); return w

    def settings_page(self):
        w=QWidget(); box=QVBoxLayout(w); p,b=self.panel("Microphone and speaker", "Choose the microphone you speak into and the device that should play the monitored audio.")
        b.addWidget(QLabel("Microphone input")); self.input_box=QComboBox(); b.addWidget(self.input_box)
        b.addWidget(QLabel("Speaker output")); self.output_box=QComboBox(); b.addWidget(self.output_box)
        refresh=QPushButton("Refresh devices"); refresh.clicked.connect(self.refresh_devices); start=QPushButton("Apply devices and start"); start.clicked.connect(self.start_audio); b.addWidget(refresh); b.addWidget(start); box.addWidget(p); box.addStretch(); return w

    def recording_page(self):
        w=QWidget(); box=QVBoxLayout(w); p,b=self.panel("Recording Studio", "Recordings can be made here in a future training workflow. This initial build provides the page layout; recording editing and cloud training are not connected yet.")
        b.addWidget(QLabel("Tip: use a quiet room and speak naturally when preparing voice recordings.")); box.addWidget(p); box.addStretch(); return w

    def refresh_profiles(self):
        if not hasattr(self,'profile_list'): return
        self.profile_list.clear(); self.profile_list.addItem("Default (No Model)")
        for p in self.store.list(): self.profile_list.addItem(f"{p['name']}  |  {p['id']}")

    def selected_id(self):
        item=self.profile_list.currentItem() if hasattr(self,'profile_list') else None
        if not item or item.text().startswith("Default"): return None
        return item.text().split("|")[-1].strip()

    def create_profile(self):
        name,ok=QInputDialog.getText(self,"Create voice profile","Name your voice:")
        if ok and name.strip():
            try: self.store.create(name); self.refresh_profiles()
            except Exception as e: QMessageBox.warning(self,"Could not create voice",str(e))

    def import_model(self):
        pid=self.selected_id()
        if not pid: QMessageBox.information(self,"Choose a voice","Select a voice profile first."); return
        path,_=QFileDialog.getOpenFileName(self,"Choose model file","","Model files (*.onnx *.zip *.pth *.index)")
        if path:
            try: self.store.import_model(pid,path); QMessageBox.information(self,"Model imported","The file was stored. It has not been loaded or run.")
            except Exception as e: QMessageBox.warning(self,"Import failed",str(e))

    def activate_profile(self):
        try: self.store.set_active(self.selected_id()); QMessageBox.information(self,"Voice selected","Your selection was saved. Live AI conversion is not active until a compatible engine is installed.")
        except Exception as e: QMessageBox.warning(self,"Could not select voice",str(e))

    def delete_profile(self):
        pid=self.selected_id()
        if pid:
            if QMessageBox.question(self,"Delete voice","Delete this voice profile and its stored files?") == QMessageBox.Yes:
                self.store.delete(pid); self.refresh_profiles()

    def save_settings(self):
        pid=self.selected_id()
        if not pid: QMessageBox.information(self,"Default voice","Select a custom voice to save its settings."); return
        mode={"Low Delay":"low_delay","Balanced":"balanced","High Quality":"high_quality"}[self.mode.currentText()]
        self.store.set_settings(pid,{"volume":self.volume.value()/100,"mode":mode})
        QMessageBox.information(self,"Saved","Your settings have been saved.")

    def refresh_devices(self):
        try:
            import sounddevice as sd
            devices=sd.query_devices(); self.input_box.clear(); self.output_box.clear()
            self.input_box.addItem("System default",None); self.output_box.addItem("System default",None)
            for i,d in enumerate(devices):
                if d.get("max_input_channels",0)>0: self.input_box.addItem(d["name"],i)
                if d.get("max_output_channels",0)>0: self.output_box.addItem(d["name"],i)
        except Exception as e: self.status.setText(f"Audio device check: {e}")

    def start_audio(self):
        try:
            self.engine.start(self.input_box.currentData(),self.output_box.currentData()); self.status.setText("Microphone audio is running (pass-through)")
        except Exception as e: QMessageBox.warning(self,"Could not start audio",str(e))

    def toggle_audio(self):
        if self.engine.running:
            self.engine.stop(); self.dashboard_toggle.setText("Start microphone audio"); self.status.setText("Microphone stopped")
        else:
            self.start_audio(); self.dashboard_toggle.setText("Stop microphone audio")

    def refresh_status(self):
        if self.engine.running: self.status.setText(f"Audio running · callback {self.engine.last_callback_ms:.1f} ms · dropouts {self.engine.dropouts}")

    def closeEvent(self,event):
        self.engine.stop(); super().closeEvent(event)

def run():
    app=QApplication(sys.argv); app.setStyleSheet(STYLE); win=MainWindow(); win.show(); sys.exit(app.exec())
