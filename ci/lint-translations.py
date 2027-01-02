#!/usr/bin/env python3

"""
Compares placeholders like "%1$s" and the quotes around them in translations with the English source.

Only the direct surroundings of placeholders are checked, because punctuation and apostrophes in the
rest of the text depend on the language. Errors must be fixed in Crowdin, not in the XML files.
"""

import glob
import os
import re
import sys
from xml.parsers import expat

# False positives: (language, string name), e.g. ("fr", "some_string")
IGNORED = set()

QUOTE = "['\"`´‘’‚‛“”„‟«»‹›「」『』׳״]"
GUILLEMET = "[«»‹›]"
PLACEHOLDER = re.compile(r"%(?:(\d+)\$)?[-#+0,(]*\d*(?:\.\d+)?([a-zA-Z])")
# Invisible characters that control the text direction, e.g. in Hebrew. Text in the file is in logical
# order, so "before" and "after" a placeholder have the same meaning in RTL languages.
BIDI_CONTROLS = re.compile("[\u061c\u200e\u200f\u202a-\u202e\u2066-\u2069]")


def parse(path):
    """Returns {(name, quantity or index): (line, text)}"""
    result = {}
    parent = None
    key = None
    line = 0
    index = 0
    text = []
    parser = expat.ParserCreate()

    def start(tag, attrs):
        nonlocal parent, key, line, index, text
        if tag in ("plurals", "string-array"):
            parent = attrs["name"]
            index = 0
        elif tag == "string" or (tag == "item" and parent):
            if tag == "string":
                key = (attrs["name"], None)
            else:
                key = (parent, attrs.get("quantity", index))
                index += 1
            line = parser.CurrentLineNumber
            text = []

    def end(tag):
        nonlocal parent, key
        if tag in ("plurals", "string-array"):
            parent = None
        elif tag in ("string", "item") and key:
            result[key] = (line, normalize("".join(text)))
            key = None

    parser.StartElementHandler = start
    parser.EndElementHandler = end
    parser.CharacterDataHandler = lambda data: text.append(data)
    with open(path, "rb") as file:
        parser.ParseFile(file)
    return result


def normalize(text):
    """Converts the text to what's shown to the user, except for placeholders and escapes like \\n"""
    text = BIDI_CONTROLS.sub("", text)
    # Android drops unescaped double quotes
    return re.sub(r"\\(['\"])|\"", lambda m: m.group(1) or "", text)


def find_placeholders(text):
    """Returns [(id, text before, text after)], "%s" and "%1$s" have the same id"""
    # Keep the length, so that the positions still match
    masked = text.replace("%%", "\0\0")
    result = []
    for position, match in enumerate(PLACEHOLDER.finditer(masked), start=1):
        placeholder = f"%{match.group(1) or position}${match.group(2)}"
        result.append((placeholder, text[:match.start()], text[match.end():]))
    return result


def check_quotes(lang, placeholder, before, after):
    errors = []
    opening = re.search(rf"({QUOTE})(\s*)$", before)
    closing = re.match(rf"(\s*)({QUOTE})", after)
    if not opening and not closing:
        # Leaving out the quotes altogether is fine
        return errors
    if not opening:
        errors.append(f"missing quote before {placeholder}")
    if not closing:
        errors.append(f"missing quote after {placeholder}")

    found = [opening.groups()] if opening else []
    found += [closing.groups()[::-1]] if closing else []
    for quote, space in found:
        # French uses spaces inside of guillemets: « foo »
        if space and not (lang == "fr" and re.match(GUILLEMET, quote)):
            errors.append(f"space between quote and {placeholder}")

    # A quote after a letter is an apostrophe: l''%1$s'
    duplicate = re.search(rf"(?<!\w){QUOTE}\s*{QUOTE}\s*$", before)
    # The first quote may belong to the previous placeholder: '%1$s' '%2$s'
    if duplicate and not re.search(rf"{PLACEHOLDER.pattern}\s*$", before[:duplicate.start()]):
        errors.append(f"duplicate quote before {placeholder}")
    # The second quote may belong to the next placeholder: '%1$s' '%2$s'
    duplicate = re.match(rf"\s*{QUOTE}\s*{QUOTE}(?!\s*{PLACEHOLDER.pattern})", after)
    # Turkish separates suffixes with an apostrophe: '%1$s''i
    if duplicate and not (lang == "tr" and re.match(rf"{QUOTE}{QUOTE}\w", after)):
        errors.append(f"duplicate quote after {placeholder}")
    return errors


def check_string(lang, quantity, source, translation):
    source_placeholders = find_placeholders(source)
    placeholders = find_placeholders(translation)
    expected = {p[0] for p in source_placeholders}
    actual = {p[0] for p in placeholders}

    missing = expected - actual
    if quantity in ("zero", "one", "two"):
        # The number may be written as word, e.g. "One new notification"
        missing = {p for p in missing if not p.endswith("d")}
    errors = [f"missing placeholder {p}" for p in sorted(missing)]
    errors += [f"unexpected placeholder {p}" for p in sorted(actual - expected)]

    quoted = {
        placeholder for placeholder, before, after in source_placeholders
        if re.search(rf"{QUOTE}$", before) and re.match(QUOTE, after)
    }
    for placeholder, before, after in placeholders:
        if placeholder in quoted:
            errors += check_quotes(lang, placeholder, before, after)
    return errors


def main():
    error_count = 0
    file_count = 0
    for source_file in sorted(glob.glob("*/src/*/res/values/strings.xml")):
        source = parse(source_file)
        res_dir = os.path.dirname(os.path.dirname(source_file))
        for file in sorted(glob.glob(f"{res_dir}/values-*/strings.xml")):
            lang = os.path.basename(os.path.dirname(file)).removeprefix("values-")
            if re.fullmatch(r"v\d+", lang):
                # Android version, not a language
                continue
            file_count += 1
            for (name, quantity), (line, text) in parse(file).items():
                # Translations may have more quantities than English
                reference = source.get((name, quantity)) or source.get((name, "other"))
                if reference is None or (lang, name) in IGNORED:
                    continue
                for error in check_string(lang, quantity, reference[1], text):
                    error_count += 1
                    print(f"{file}:{line}: {name}: {error}")
                    if os.environ.get("GITHUB_ACTIONS") == "true":
                        message = f"{name}: {error}".replace("%", "%25")
                        print(f"::error file={file},line={line}::{message}")

    print(f"Checked {file_count} files, found {error_count} errors")
    if file_count == 0:
        print("No translations found, run this script from the root of the repository")
        return 1
    return 1 if error_count else 0


if __name__ == "__main__":
    sys.exit(main())
