"""HeyGen Turbo Free adapter: fixed request shape, JSON audio URL, voice list."""
import unittest

from threadstudio.voice_api import KINDS, DEFAULTS, heygen_voices, request_audio


class _Resp:
    def __init__(self, status=200, payload=None, content=b''):
        self.status_code = status
        self._payload = payload
        self.content = content

    def json(self):
        return self._payload


class _Session:
    def __init__(self):
        self.posts = []
        self.gets = []

    def post(self, url, **kw):
        self.posts.append((url, kw))
        return _Resp(200, {'data': {'audio_url': 'https://cdn.example/voice.wav'}})

    def get(self, url, **kw):
        self.gets.append((url, kw))
        if 'voices' in url:
            return _Resp(200, {'data': [
                {'voice_id': 'v1', 'name': 'Annie', 'language': 'en', 'gender': 'female', 'status': 'ACTIVE'},
                {'voice_id': 'v2', 'name': 'Old', 'language': 'en', 'gender': 'male', 'status': 'INACTIVE'},
                {'name': 'No id'},
            ]})
        return _Resp(200, content=b'WAVDATA')


PROFILE = {'kind': KINDS[4], **DEFAULTS[KINDS[4]], 'voice': 'v1'}


class HeyGenTests(unittest.TestCase):
    def test_defaults_are_prefilled(self):
        d = DEFAULTS[KINDS[4]]
        self.assertEqual(d['endpoint'], 'https://api.heygen.com/v3/models/audio/tts')
        self.assertEqual(d['model'], 'heygen-voice-1-turbo-free')
        self.assertEqual(d['key_header'], 'X-Api-Key')
        self.assertEqual(d['key_prefix'], '')

    def test_request_uses_free_model_and_downloads_url(self):
        s = _Session()
        out = request_audio(PROFILE, 'KEY', 'Xin chào', session=s)
        self.assertEqual(out, b'WAVDATA')
        url, kw = s.posts[0]
        self.assertEqual(kw['json'], {'text': 'Xin chào', 'voice_id': 'v1', 'model': 'heygen-voice-1-turbo-free'})
        self.assertEqual(kw['headers']['X-Api-Key'], 'KEY')
        # The signed audio URL is fetched WITHOUT the API key.
        self.assertNotIn('X-Api-Key', s.gets[0][1].get('headers', {}))

    def test_voice_list_filters_inactive_and_idless(self):
        voices = heygen_voices('KEY', session=_Session())
        self.assertEqual(voices, [{'voice_id': 'v1', 'name': 'Annie', 'language': 'en', 'gender': 'female'}])


if __name__ == '__main__':
    unittest.main()
