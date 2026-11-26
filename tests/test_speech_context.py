"""Context disambiguation for ambiguous abbreviations + og:video extraction."""
import unittest

from threadstudio.speech_text import expand_speech
from threadstudio.source import embed_video, og_video


class BtMeaningTests(unittest.TestCase):
    def check(self, text, expected):
        self.assertIn(expected, expand_speech(text))

    def test_subject_plus_noun_means_know(self):
        # The exact sentence a user flagged: 'T bt con tôm...' = I KNOW the shrimp...
        self.check('T bt con tôm đang bị quấy rối nhưng ko giải thích dc', 'biết con tôm')

    def test_question_context_means_know(self):
        self.check('có ai bt không', 'biết không')
        self.check('t chưa bt chuyện này', 'chưa biết chuyện')

    def test_normal_contexts_stay_normal(self):
        self.check('mọi thứ vẫn bt thôi', 'bình thường')
        self.check('sống bt như bao người', 'bình thường như')
        self.check('nhìn nó bt lắm', 'bình thường lắm')
        self.check('nó đẹp bt', 'đẹp bình thường')


class OgVideoTests(unittest.TestCase):
    def test_extracts_mp4(self):
        html = '<html><head><meta property="og:video" content="https://cdn.example/clip.mp4?x=1" /></head></html>'
        self.assertEqual(og_video(html, 'https://www.threads.com/@u/post/ABC'),
                         {'type': 'video', 'url': 'https://cdn.example/clip.mp4?x=1'})

    def test_missing_or_insecure_returns_none(self):
        self.assertIsNone(og_video('<html><head></head></html>', 'https://www.threads.com/@u/post/ABC'))
        self.assertIsNone(og_video('<meta property="og:video" content="http://cdn.example/clip.mp4" />',
                                   'https://www.threads.com/@u/post/ABC'))


class _Resp:
    ok = True

    def __init__(self, text):
        self.text = text


class _Session:
    def __init__(self, text):
        self._text = text

    def get(self, url, headers=None, timeout=None):
        assert url.endswith('/embed')
        return _Resp(self._text)


class EmbedVideoTests(unittest.TestCase):
    def test_extracts_and_unescapes_mp4(self):
        html = '<video src="https://cdn.example/v.mp4?_nc_cat=1&amp;_nc_sid=2"></video>'
        self.assertEqual(embed_video('https://www.threads.com/@u/post/ABC', _Session(html)),
                         {'type': 'video', 'url': 'https://cdn.example/v.mp4?_nc_cat=1&_nc_sid=2'})

    def test_no_mp4_returns_none(self):
        self.assertIsNone(embed_video('https://www.threads.com/@u/post/ABC', _Session('<html></html>')))


if __name__ == '__main__':
    unittest.main()
