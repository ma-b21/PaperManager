# core/utils.py
import hashlib

def generate_paper_hash(title: str, authors: list) -> str:
    """生成唯一 hash(title + authors)"""
    base = (title.strip().lower() + '|' + '|'.join(a.strip().lower() for a in authors))
    return hashlib.sha256(base.encode('utf-8')).hexdigest()
