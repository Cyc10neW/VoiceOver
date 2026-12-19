from pathlib import Path
import pytest
from voiceover.models import ProfileStore

def test_create_rename_active_delete(tmp_path):
    store=ProfileStore(tmp_path/"profiles")
    p=store.create("Test Voice")
    assert store.get(p["id"])["name"] == "Test Voice"
    store.rename(p["id"],"New Name")
    store.set_active(p["id"])
    assert store.active()["name"] == "New Name"
    store.delete(p["id"])
    assert store.active() is None

def test_reject_bad_id(tmp_path):
    store=ProfileStore(tmp_path/"profiles")
    with pytest.raises(ValueError): store.get("../../bad")

def test_settings_validation(tmp_path):
    store=ProfileStore(tmp_path/"profiles")
    p=store.create("Test")
    store.set_settings(p["id"],{"volume":1.2})
    with pytest.raises(ValueError): store.set_settings(p["id"],{"volume":9})
