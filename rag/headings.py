"""Section-heading detection shared by text extraction and chunking."""
import re

HEADING_NUM = re.compile(
    r"^(?:\d{1,2}(?:\.\d{1,2}){1,4}\.?|\d{1,2}|Appendix [A-Z])\s+[A-Z][^.!?;:]{2,80}$"
)
HEADING_CTRL = re.compile(r"^[A-Z]{2}-\d{1,2}(?:\(\d+\))?\s+[A-Z][A-Za-z ,/&|()-]{2,80}$")


def is_heading(line):
    """Short numbered section heading ('3.2.1 Detection') or SP 800-53 control heading ('AC-2 ACCOUNT MANAGEMENT')."""
    return (len(line.split()) <= 14
            and bool(HEADING_NUM.match(line) or HEADING_CTRL.match(line))
            and bool(re.search(r"[A-Za-z]{4,}", line)))  # rejects "41 USC 4713"
