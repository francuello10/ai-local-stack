#!/usr/bin/env python3
"""
📖 ADD_WORD — CLI tool to add phonetic corrections to vocabulary.py

Usage:
    python3 add_word.py "Teo" "Tevez"
    python3 add_word.py "conversal" "Vercel"

Adds a new entry to PHONETIC_CORRECTIONS in vocabulary.py.
"""
import sys
import os

VOCAB_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "vocabulary.py")

def add_word(misheard, correct):
    """Add a phonetic correction entry to vocabulary.py."""
    entry = f'    r"\\b{misheard}\\b": "{correct}",'

    with open(VOCAB_FILE, "r") as f:
        content = f.read()

    # Check if entry already exists
    if f'"{correct}"' in content and misheard.lower() in content.lower():
        print(f"⚠️  '{misheard}' → '{correct}' already exists or similar entry found.")
        return False

    # Find the CUSTOM section or create it before the closing brace
    marker = "# CUSTOM (added via add_word.py)"
    if marker in content:
        # Add after the marker
        content = content.replace(marker, f"{marker}\n{entry}")
    else:
        # Add a new section before the closing brace of PHONETIC_CORRECTIONS
        # Find the last entry before the closing }
        lines = content.split("\n")
        insert_idx = None
        for i in range(len(lines) - 1, -1, -1):
            if lines[i].strip() == "}":
                insert_idx = i
                break

        if insert_idx is None:
            print("❌ Could not find PHONETIC_CORRECTIONS dict in vocabulary.py")
            return False

        new_lines = (
            lines[:insert_idx] +
            [
                "",
                f"    # =============================================",
                f"    # {marker}",
                f"    # =============================================",
                entry,
            ] +
            lines[insert_idx:]
        )
        content = "\n".join(new_lines)

    with open(VOCAB_FILE, "w") as f:
        f.write(content)

    print(f"✅ Added: '{misheard}' → '{correct}'")
    print(f"   Entry: {entry}")
    return True


if __name__ == "__main__":
    if len(sys.argv) != 3:
        print("Usage: python3 add_word.py <misheard> <correct>")
        print("Example: python3 add_word.py 'Teo' 'Tevez'")
        sys.exit(1)

    misheard = sys.argv[1]
    correct = sys.argv[2]
    success = add_word(misheard, correct)
    sys.exit(0 if success else 1)
