"""Shared display-only cleanup; never mutate raw PGE descriptions."""
import re

def clean_description(text):
    return re.sub(r',\s*(?:,\s*)+', ', ', (text or '').strip())
