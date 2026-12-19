from __future__ import annotations
import json
import os
import re
import shutil
import tempfile
import uuid
from pathlib import Path
from typing import Any

PROFILE_ID = re.compile(r"^[a-f0-9]{32}$")
DEFAULT_SETTINGS = {
    "pitch": 0, "volume": 1.0, "noise_reduction": True,
    "mode": "balanced", "input_device": None, "output_device": None,
}

class ProfileStore:
    """Stores profile metadata and model files locally. Model files are never executed here."""
    def __init__(self, root: str | Path = "data/profiles"):
        self.root = Path(root).resolve()
        self.root.mkdir(parents=True, exist_ok=True)
        self.active_file = self.root / "active_profile.json"

    def _path(self, profile_id: str) -> Path:
        if not isinstance(profile_id, str) or not PROFILE_ID.fullmatch(profile_id):
            raise ValueError("That voice profile ID is not valid.")
        path = (self.root / profile_id).resolve()
        if path.parent != self.root:
            raise ValueError("Invalid profile location.")
        return path

    def _write_json(self, path: Path, value: dict[str, Any]) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        fd, temp_name = tempfile.mkstemp(dir=path.parent, suffix=".tmp")
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as f:
                json.dump(value, f, indent=2)
                f.flush()
            Path(temp_name).replace(path)
        finally:
            Path(temp_name).unlink(missing_ok=True)

    def create(self, name: str) -> dict[str, Any]:
        name = name.strip()
        if not name or len(name) > 64:
            raise ValueError("Give this voice a name between 1 and 64 characters.")
        pid = uuid.uuid4().hex
        folder = self._path(pid)
        (folder / "models").mkdir(parents=True)
        (folder / "recordings").mkdir()
        profile = {"id": pid, "name": name, "model_file": None,
                   "created_at": __import__("datetime").datetime.now().isoformat(),
                   "settings": DEFAULT_SETTINGS.copy(), "versions": []}
        self._write_json(folder / "profile.json", profile)
        return profile

    def list(self) -> list[dict[str, Any]]:
        items = []
        for file in self.root.glob("*/profile.json"):
            try:
                items.append(json.loads(file.read_text(encoding="utf-8")))
            except (OSError, json.JSONDecodeError):
                continue
        return sorted(items, key=lambda p: p.get("name", "").casefold())

    def get(self, profile_id: str) -> dict[str, Any]:
        path = self._path(profile_id) / "profile.json"
        if not path.is_file():
            raise FileNotFoundError("Voice profile was not found.")
        return json.loads(path.read_text(encoding="utf-8"))

    def save(self, profile: dict[str, Any]) -> None:
        self._write_json(self._path(profile["id"]) / "profile.json", profile)

    def rename(self, profile_id: str, name: str) -> dict[str, Any]:
        profile = self.get(profile_id)
        name = name.strip()
        if not name or len(name) > 64:
            raise ValueError("Give this voice a name between 1 and 64 characters.")
        profile["name"] = name
        self.save(profile)
        return profile

    def set_settings(self, profile_id: str, changes: dict[str, Any]) -> dict[str, Any]:
        allowed = {"pitch", "volume", "noise_reduction", "mode"}
        if set(changes) - allowed:
            raise ValueError("One or more settings are not supported.")
        profile = self.get(profile_id)
        current = profile["settings"]
        for key, value in changes.items():
            if key == "pitch" and (not isinstance(value, (int, float)) or not -12 <= value <= 12):
                raise ValueError("Pitch must be between -12 and 12.")
            if key == "volume" and (not isinstance(value, (int, float)) or not 0 <= value <= 2):
                raise ValueError("Volume must be between 0 and 2.")
            if key == "noise_reduction" and not isinstance(value, bool):
                raise ValueError("Noise reduction must be on or off.")
            if key == "mode" and value not in {"low_delay", "balanced", "high_quality"}:
                raise ValueError("Choose Low Delay, Balanced, or High Quality.")
            current[key] = value
        self.save(profile)
        return profile

    def import_model(self, profile_id: str, source: str | Path) -> dict[str, Any]:
        src = Path(source)
        if not src.is_file() or src.suffix.lower() not in {".onnx", ".zip", ".pth", ".index"}:
            raise ValueError("Choose a supported model file: ONNX, ZIP, PTH, or INDEX.")
        if src.stat().st_size > 1024 * 1024 * 1024:
            raise ValueError("This model is larger than the 1 GB import limit.")
        profile = self.get(profile_id)
        dest_dir = self._path(profile_id) / "models"
        dest = dest_dir / f"{uuid.uuid4().hex}_{src.name}"
        shutil.copy2(src, dest)
        profile["model_file"] = dest.name
        profile["versions"].append({"file": dest.name, "added_at": __import__("datetime").datetime.now().isoformat()})
        self.save(profile)
        return profile

    def set_active(self, profile_id: str | None) -> None:
        if profile_id is not None:
            self.get(profile_id)
        self._write_json(self.active_file, {"profile_id": profile_id})

    def active(self) -> dict[str, Any] | None:
        if not self.active_file.exists():
            return None
        data = json.loads(self.active_file.read_text(encoding="utf-8"))
        pid = data.get("profile_id")
        return self.get(pid) if pid else None

    def delete(self, profile_id: str) -> None:
        self._path(profile_id)
        if self.active() and self.active()["id"] == profile_id:
            self.set_active(None)
        shutil.rmtree(self._path(profile_id))
