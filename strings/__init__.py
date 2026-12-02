import os
import re
from typing import List

import yaml

languages = {}
languages_present = {}


def get_string(lang: str):
    return languages.get(lang, languages["en"])


def _get_lang_name(data: dict, fallback: str) -> str:
    if not isinstance(data, dict):
        return fallback
    return data.get("name") or data.get("Name") or fallback


def _fallback_parse_yml(raw_text: str) -> dict:
    """Fallback parser for malformed YAML lines like missing ':'."""
    parsed = {}
    key_pattern = re.compile(r"^([A-Za-z0-9_]+)\s*:\s*(.*)$")
    current_key = None
    current_val_lines = []

    def flush():
        nonlocal current_key, current_val_lines
        if current_key is None:
            return
        raw_val = "\n".join(current_val_lines).strip()
        if len(raw_val) >= 2 and raw_val.startswith('"') and raw_val.endswith('"'):
            inner = raw_val[1:-1]
            # Escape stray unescaped double quotes inside value
            inner = re.sub(r'(?<!\\)"', r'\"', inner)
            try:
                val = yaml.safe_load(f'"{inner}"')
            except Exception:
                val = inner.replace("\\n", "\n")
            parsed[current_key] = val
        else:
            try:
                val = yaml.safe_load(raw_val)
                parsed[current_key] = val if val is not None else raw_val
            except Exception:
                parsed[current_key] = raw_val
        current_key = None
        current_val_lines = []

    for line in raw_text.splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        m = key_pattern.match(line)
        if m:
            flush()
            current_key = m.group(1)
            current_val_lines = [m.group(2)]
        elif current_key is not None:
            current_val_lines.append(line)

    flush()
    return parsed


def _load_yml_safe(file_path: str) -> dict:
    with open(file_path, encoding="utf8") as f:
        raw_text = f.read()
    try:
        data = yaml.safe_load(raw_text)
        if isinstance(data, dict):
            return data
    except yaml.YAMLError as e:
        print(f"YAML warning in '{file_path}': {e}. Using fallback parser.")
    return _fallback_parse_yml(raw_text)


en_path = r"./strings/langs/en.yml"
if os.path.exists(en_path):
    en_data = _load_yml_safe(en_path)
    languages["en"] = en_data
    languages_present["en"] = _get_lang_name(en_data, "English")
else:
    raise FileNotFoundError("Missing ./strings/langs/en.yml")

for filename in os.listdir(r"./strings/langs/"):
    if not filename.endswith(".yml"):
        continue
    language_name = filename[:-4]
    if language_name == "en":
        continue

    file_path = os.path.join(r"./strings/langs/", filename)
    try:
        lang_data = _load_yml_safe(file_path)
        for item, value in languages["en"].items():
            if item not in lang_data:
                lang_data[item] = value

        languages[language_name] = lang_data
        languages_present[language_name] = _get_lang_name(lang_data, language_name)
    except Exception as e:
        print(f"There is some issue with the language file '{filename}': {e}")
        exit(1)
