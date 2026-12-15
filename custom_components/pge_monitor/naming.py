"""Display names without repeating the PGE prefix."""
import re

def device_name(title):
    title = re.sub(r"^(?:PGE(?:\s+|$))+", "", title.strip(), flags=re.IGNORECASE).strip()
    return f"PGE {title}" if title else "PGE"
