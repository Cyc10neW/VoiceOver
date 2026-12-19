from __future__ import annotations
import argparse
import sys

def main():
    parser = argparse.ArgumentParser(description="VoiceOver desktop")
    parser.add_argument("--list-devices", action="store_true", help="Show available microphones and speakers")
    args = parser.parse_args()
    if args.list_devices:
        try:
            import sounddevice as sd
            print(sd.query_devices())
        except Exception as exc:
            print(f"Could not list audio devices: {exc}", file=sys.stderr)
        return
    from voiceover.ui.main_window import run
    run()

if __name__ == "__main__":
    main()
