"""AI proofreading for narration text, via any OpenAI-compatible chat API.

One adapter covers every free tier that speaks the OpenAI chat-completions
dialect (Groq, Google Gemini, OpenRouter, Pollinations...). The API key is
stored DPAPI-encrypted exactly like the TTS voice profiles. Any failure
raises and the caller falls back to the local dictionary — AI is an
accelerator, never a single point of failure for rendering.
"""
import json
import re
import uuid

import requests

from .secrets import protect, unprotect
from .voice_api import validate_endpoint

# name -> (endpoint, model, needs_key). All four have a genuinely free tier.
PRESETS = {
    'Groq (free)': ('https://api.groq.com/openai/v1/chat/completions', 'llama-3.3-70b-versatile', True),
    'Google Gemini (free)': ('https://generativelanguage.googleapis.com/v1beta/openai/chat/completions', 'gemini-2.5-flash-lite', True),
    'OpenRouter (free)': ('https://openrouter.ai/api/v1/chat/completions', 'meta-llama/llama-3.3-70b-instruct:free', True),
    'Pollinations (free, không cần key)': ('https://text.pollinations.ai/openai', 'openai-fast', False),
    'Tùy chỉnh (OpenAI-compatible)': ('https://api.openai.com/v1/chat/completions', '', True),
}

SYSTEM = (
    'Bạn chuẩn bị văn bản tiếng Việt cho giọng đọc TTS từ bài/comment trên Threads. '
    'Với MỖI đoạn trong danh sách đầu vào, hãy: sửa lỗi chính tả và thêm dấu tiếng Việt đúng; '
    'viết đầy đủ các từ viết tắt/teencode theo đúng ngữ cảnh (ví dụ: ko -> không, đc -> được, '
    'hn tùy ngữ cảnh là hôm nay hoặc Hà Nội); giữ nguyên ý, giọng điệu, tên riêng, số liệu, '
    'emoji đã bị loại nên không cần thêm lại; không thêm thông tin, không tóm tắt, không dịch. '
    'Đồng thời liệt kê vào "new_words" mọi từ viết tắt bạn đã mở rộng mà KHÔNG có trong từ điển '
    'hiện tại được cung cấp (khóa viết thường, không dấu cách; giá trị là dạng đầy đủ). '
    'Chỉ trả về JSON đúng dạng {"items": ["đoạn 1 đã sửa", ...], "new_words": {"vt": "đầy đủ"}} '
    'với số phần tử items bằng đúng số đoạn đầu vào, theo cùng thứ tự. Không giải thích thêm.'
)


def public_profile(profile):
    return {k: v for k, v in profile.items() if k not in {'secret', 'api_key', 'token'}}


def save_profile(store, profile, key='', profile_id=None):
    profiles = store.get_setting('text_apis', {})
    pid = profile_id or uuid.uuid4().hex
    p = public_profile(profile); p['id'] = pid
    if not p.get('name', '').strip():
        raise ValueError('Nhập tên cấu hình AI.')
    if p.get('preset') not in PRESETS:
        raise ValueError('Nhà cung cấp AI không hợp lệ.')
    validate_endpoint(p.get('endpoint', ''))
    if not p.get('model', '').strip():
        raise ValueError('Nhập tên model AI.')
    old = profiles.get(pid, {})
    p['secret'] = protect(key) if key else old.get('secret', '')
    if old.get('secret') and not key and p.get('endpoint') != old.get('endpoint'):
        raise ValueError('Khi đổi địa chỉ API, nhập lại API key cho đích mới.')
    profiles[pid] = p; store.setting('text_apis', profiles)
    return pid


def get_key(store, profile):
    stored = store.get_setting('text_apis', {}).get(profile.get('id', ''))
    if not stored:
        raise ValueError('Cấu hình AI đã bị gỡ. Chọn lại trước khi chạy.')
    if stored.get('endpoint') != profile.get('endpoint'):
        raise ValueError('Địa chỉ API AI đã thay đổi. Lưu lại cấu hình trước khi chạy.')
    return unprotect(stored['secret']) if stored.get('secret') else ''


def _parse_reply(content, count):
    text = re.sub(r'^```(?:json)?|```$', '', (content or '').strip(), flags=re.MULTILINE).strip()
    start, end = text.find('{'), text.rfind('}')
    if start < 0 or end <= start:
        raise RuntimeError('AI không trả JSON hợp lệ. Nội dung gốc được giữ nguyên.')
    data = json.loads(text[start:end + 1])
    items = data.get('items')
    if not isinstance(items, list) or len(items) != count or any(not isinstance(x, str) or not x.strip() for x in items):
        raise RuntimeError('AI trả thiếu/thừa đoạn so với đầu vào. Nội dung gốc được giữ nguyên.')
    words = {}
    raw = data.get('new_words') or {}
    if isinstance(raw, dict):
        for k, v in raw.items():
            k = str(k).strip().casefold(); v = str(v).strip()
            # A learnable abbreviation is one short token expanding to real words.
            if k and v and ' ' not in k and len(k) <= 8 and k != v.casefold():
                words[k] = v
    return [x.strip() for x in items], words


def correct_texts(texts, profile, store, known_words=None, session=None):
    """Return (corrected_texts, new_words). Raises on any API/parse failure."""
    texts = [str(t) for t in texts]
    if not texts:
        return [], {}
    key = get_key(store, profile)
    if PRESETS.get(profile.get('preset'), ('', '', True))[2] and not key:
        raise ValueError('Cấu hình AI này cần API key. Mở "Cấu hình AI" và nhập key trước.')
    payload = {
        'model': profile['model'],
        'temperature': 0.2,
        'messages': [
            {'role': 'system', 'content': SYSTEM},
            {'role': 'user', 'content': json.dumps(
                {'dictionary': known_words or {}, 'texts': texts}, ensure_ascii=False)},
        ],
    }
    headers = {'Content-Type': 'application/json'}
    if key:
        headers['Authorization'] = 'Bearer ' + key
    s = session or requests.Session()
    try:
        r = s.post(validate_endpoint(profile['endpoint']), json=payload, headers=headers, timeout=(15, 120), allow_redirects=False)
    except requests.RequestException:
        raise RuntimeError('Kết nối API AI bị gián đoạn. Nội dung gốc được giữ nguyên.') from None
    if r.status_code != 200:
        raise RuntimeError(f'API AI trả HTTP {r.status_code}. Kiểm tra key, model và hạn mức free. Nội dung gốc được giữ nguyên.')
    try:
        content = r.json()['choices'][0]['message']['content']
    except Exception:
        raise RuntimeError('API AI trả phản hồi lạ. Nội dung gốc được giữ nguyên.') from None
    items, words = _parse_reply(content, len(texts))
    for original, fixed in zip(texts, items):
        if len(fixed) > max(60, 3 * len(original)):
            raise RuntimeError('AI trả một đoạn dài bất thường. Nội dung gốc được giữ nguyên.')
    return items, words


def correct_posts(data, profile, store, log=print):
    """Fill `spoken` for posts that have none yet (never touches reviewed text).

    Returns the number of posts corrected. Raises on API failure so the
    caller decides the fallback; posts are only mutated after a full,
    validated reply, so a failure leaves the data untouched.
    """
    posts = data.get('posts', [])
    targets = [p for p in posts if p.get('spoken') is None and (p.get('text') or '').strip()]
    if not targets:
        return 0
    known = store.get_setting('speech_replacements', {})
    items, words = correct_texts([p['text'] for p in targets], profile, store, known)
    for post, fixed in zip(targets, items):
        post['spoken'] = fixed
    if words:
        merged = dict(known); new = {k: v for k, v in words.items() if k not in merged}
        if new:
            merged.update(new); store.setting('speech_replacements', merged)
            log(f'AI đã học {len(new)} từ viết tắt mới vào từ điển riêng: ' + ', '.join(sorted(new)))
    log(f'AI đã sửa chính tả/viết tắt cho {len(targets)} đoạn lời đọc.')
    return len(targets)
