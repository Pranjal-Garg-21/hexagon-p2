"""Loading of the project's JSONL data files (one place, so formats can change in one place)."""
import json
from pathlib import Path

from .config import CHUNKS_PATH, PAGES_PATH, QUESTIONS_PATH


def load_jsonl(path) -> list[dict]:
    return [json.loads(line) for line in Path(path).read_text().splitlines() if line.strip()]


def load_chunks(path=None) -> list[dict]:
    """Chunks: {chunk_id, doc_id, title, page_start, page_end, section, text, ...}"""
    return load_jsonl(path or CHUNKS_PATH)


def load_pages(path=None) -> list[dict]:
    """Cleaned pages: {doc_id, page, text, is_toc, n_words}"""
    return load_jsonl(path or PAGES_PATH)


def load_questions(path=None) -> list[dict]:
    """Eval questions: {id, type, answerable, question, reference_answer, gold[...], ...}"""
    return load_jsonl(path or QUESTIONS_PATH)


def questions_by_id(path=None) -> dict[str, dict]:
    return {q["id"]: q for q in load_questions(path)}
