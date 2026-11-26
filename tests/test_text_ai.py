"""AI proofreading adapter: reply parsing, validation, dictionary learning."""
import json
import tempfile
import unittest
from pathlib import Path

from threadstudio.store import Store
from threadstudio.text_ai import PRESETS, correct_posts, correct_texts, save_profile


class FakeResponse:
    def __init__(self, payload, status=200):
        self._payload = payload; self.status_code = status

    def json(self):
        return self._payload


class FakeSession:
    def __init__(self, content, status=200):
        self.content = content; self.status = status; self.calls = []

    def post(self, url, json=None, headers=None, timeout=None, allow_redirects=None):
        self.calls.append((url, json, headers))
        return FakeResponse({'choices': [{'message': {'content': self.content}}]}, self.status)


class TextAiTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(); self.store = Store(Path(self.tmp.name) / 't.db')
        preset = 'Pollinations (free, không cần key)'
        url, model, _ = PRESETS[preset]
        self.pid = save_profile(self.store, {'name': 'Test', 'preset': preset, 'endpoint': url, 'model': model})
        self.profile = {'id': self.pid, 'name': 'Test', 'preset': preset, 'endpoint': url, 'model': model}

    def tearDown(self):
        self.tmp.cleanup()

    def test_corrects_and_learns_new_words(self):
        reply = json.dumps({'items': ['Hôm nay không mưa đâu', 'Bạn biết tin này chưa?'],
                            'new_words': {'hn': 'hôm nay', 'bad key': 'x', 'ko': 'không', 'toolongword': 'y'}})
        items, words = correct_texts(['hn ko mua dau', 'bn bit tin nay chua'], self.profile, self.store, {}, FakeSession(reply))
        self.assertEqual(items, ['Hôm nay không mưa đâu', 'Bạn biết tin này chưa?'])
        self.assertEqual(words, {'hn': 'hôm nay', 'ko': 'không'})

    def test_code_fence_reply_is_accepted(self):
        reply = '```json\n{"items": ["Không"], "new_words": {}}\n```'
        items, _ = correct_texts(['ko'], self.profile, self.store, {}, FakeSession(reply))
        self.assertEqual(items, ['Không'])

    def test_count_mismatch_keeps_original_by_raising(self):
        reply = json.dumps({'items': ['chỉ một đoạn'], 'new_words': {}})
        with self.assertRaises(RuntimeError):
            correct_texts(['một', 'hai'], self.profile, self.store, {}, FakeSession(reply))

    def test_http_error_raises(self):
        with self.assertRaises(RuntimeError):
            correct_texts(['ko'], self.profile, self.store, {}, FakeSession('x', status=429))

    def test_correct_posts_only_fills_unreviewed_and_remembers_words(self):
        data = {'posts': [{'username': 'a', 'text': 'hn ko mua'},
                          {'username': 'b', 'text': 'hn ko mua', 'spoken': 'Giữ nguyên lời này'}]}
        reply = json.dumps({'items': ['Hôm nay không mưa'], 'new_words': {'hn': 'hôm nay'}})
        import threadstudio.text_ai as text_ai
        original = text_ai.requests.Session
        text_ai.requests.Session = lambda: FakeSession(reply)
        try:
            count = correct_posts(data, self.profile, self.store, log=lambda _: None)
        finally:
            text_ai.requests.Session = original
        self.assertEqual(count, 1)
        self.assertEqual(data['posts'][0]['spoken'], 'Hôm nay không mưa')
        self.assertEqual(data['posts'][1]['spoken'], 'Giữ nguyên lời này')
        self.assertEqual(self.store.get_setting('speech_replacements'), {'hn': 'hôm nay'})


if __name__ == '__main__':
    unittest.main()
