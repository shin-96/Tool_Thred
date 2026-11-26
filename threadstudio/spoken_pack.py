"""Spoken packs: pre-written reading text (by Muse) for hunted Threads posts.

Pack file format (JSON):
{
  "type": "tool_thred_spoken_pack", "version": 1,
  "posts": [
    {"url": "https://www.threads.com/@user/post/XXXX",
     "comments": [{"author": "name", "original": "raw text", "spoken": "text to read"}]}
  ]
}
The app still fetches the post by URL for the real cards/media/counts; after the
fetch, every fetched post whose text matches a pack entry gets post['spoken']
set, which speech_for_post treats as final. Unmatched posts keep the normal
dictionary/AI pipeline.
"""
import json
import re
import unicodedata


def normalize(text):
    text = unicodedata.normalize('NFC', str(text or '')).lower()
    text = re.sub(r'[^\w\s]', ' ', text, flags=re.UNICODE)
    return re.sub(r'\s+', ' ', text).strip()


def parse_pack(raw):
    """Return {canonical_url: {normalized_original: spoken}} or raise ValueError."""
    try:
        doc = json.loads(raw)
    except Exception:
        raise ValueError('File lời đọc không phải JSON hợp lệ.')
    posts = doc.get('posts') if isinstance(doc, dict) else None
    if not isinstance(posts, list) or not posts:
        raise ValueError('File lời đọc thiếu danh sách "posts".')
    from .source import validate_url
    result = {}
    for entry in posts:
        if not isinstance(entry, dict) or not entry.get('url'):
            raise ValueError('Mỗi bài trong file lời đọc phải có "url".')
        url = validate_url(str(entry['url']))
        mapping = {}
        for c in entry.get('comments') or []:
            if not isinstance(c, dict):
                continue
            original, spoken = str(c.get('original', '')), str(c.get('spoken', '')).strip()
            if original.strip() and spoken:
                mapping[normalize(original)] = spoken
        if mapping:
            result.setdefault(url, {}).update(mapping)
    if not result:
        raise ValueError('File lời đọc không có comment nào có cả "original" và "spoken".')
    return result


def apply_pack(data, mapping):
    """Set post['spoken'] for fetched posts matching the pack. Returns match count."""
    if not mapping:
        return 0
    matched = 0
    for post in data.get('posts') or []:
        spoken = mapping.get(normalize(post.get('text', '')))
        if spoken:
            post['spoken'] = spoken
            matched += 1
    return matched
