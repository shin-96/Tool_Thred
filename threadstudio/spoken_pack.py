"""Spoken packs: pre-written reading text (by Muse) for hunted Threads posts.

Pack file format (JSON):
{
  "type": "tool_thred_spoken_pack", "version": 1,
  "posts": [
    {"url": "https://www.threads.com/@user/post/XXXX",
     "comments": [
        {"author": "name", "original": "raw text", "spoken": "text to read"},
        {"author": "name", "post_index": 0, "spoken": "reading for the main post"}
     ]}
  ]
}
The app still fetches the post by URL for the real cards/media/counts; after the
fetch, every fetched post whose text matches a pack entry gets post['spoken']
set, which speech_for_post treats as final. Entries with post_index instead of
original address a post by position (0 = main post) — needed when the real
content lives in an attached image and the caption is empty or a placeholder.
Unmatched posts keep the normal dictionary/AI pipeline.
"""
import json
import re
import unicodedata


def normalize(text):
    text = unicodedata.normalize('NFC', str(text or '')).lower()
    text = re.sub(r'[^\w\s]', ' ', text, flags=re.UNICODE)
    return re.sub(r'\s+', ' ', text).strip()


def parse_pack(raw):
    """Return {canonical_url: {'by_text': {norm: spoken}, 'by_index': {int: spoken}}}."""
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
        slot = result.setdefault(url, {'by_text': {}, 'by_index': {}})
        for c in entry.get('comments') or []:
            if not isinstance(c, dict):
                continue
            spoken = str(c.get('spoken', '')).strip()
            if not spoken:
                continue
            if isinstance(c.get('post_index'), int):
                slot['by_index'][int(c['post_index'])] = spoken
            elif str(c.get('original', '')).strip():
                slot['by_text'][normalize(c['original'])] = spoken
    result = {u: s for u, s in result.items() if s['by_text'] or s['by_index']}
    if not result:
        raise ValueError('File lời đọc không có đoạn nào có "spoken".')
    return result


def apply_pack(data, pack):
    """Set post['spoken'] for fetched posts matching the pack. Returns match count.

    Accepts the current {'by_text','by_index'} shape and the legacy flat
    {normalized_text: spoken} mapping stored by older builds.
    """
    if not pack:
        return 0
    if 'by_text' in pack or 'by_index' in pack:
        by_text = pack.get('by_text') or {}
        by_index = {int(k): v for k, v in (pack.get('by_index') or {}).items()}
    else:
        by_text, by_index = pack, {}
    matched = 0
    for i, post in enumerate(data.get('posts') or []):
        spoken = by_index.get(i) or by_text.get(normalize(post.get('text', '')))
        if spoken:
            post['spoken'] = spoken
            matched += 1
    return matched
