"""Save a Gemini key outside this folder: ./connect"""
import getpass
import sys

from app.translate import KEY_FILE, ApiError, call, explain


def main() -> None:
    print("Get a free key at https://aistudio.google.com/apikey")
    key = getpass.getpass("Paste it here and press Enter (it stays hidden): ").strip()
    if not key:
        sys.exit("Nothing was pasted, so nothing changed.")
    try:
        call("models?pageSize=1", key)  # a free check that uses none of the daily limit
    except (ApiError, UnicodeError, ValueError) as e:
        sys.exit(f"Not saved. {explain(e) if isinstance(e, ApiError) else 'That is not a Gemini key.'}")
    KEY_FILE.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    KEY_FILE.touch(mode=0o600)
    KEY_FILE.chmod(0o600)
    KEY_FILE.write_text(key + "\n")
    print(f"The key works. Saved to {KEY_FILE}, readable only by you.")


if __name__ == "__main__":
    main()
