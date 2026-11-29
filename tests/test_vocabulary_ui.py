"""Exercise vocabulary persistence and real review widgets with an isolated catalog."""
import tempfile
import unittest
from pathlib import Path

import customtkinter as ctk

from threadstudio.review_ui import CommentReview
from threadstudio.speech_text import expand_speech
from threadstudio.store import Store


class ReviewHost(ctk.CTk):
    def heading(self,parent,title,detail=''):
        ctk.CTkLabel(parent,text=title).pack()

    def button(self,parent,text,cmd,**kw):
        button=ctk.CTkButton(parent,text=text,command=cmd,**kw);button.pack(side='left');return button

    def notify(self,text):pass


class VocabularyReviewTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.host=ReviewHost();cls.host.withdraw()

    @classmethod
    def tearDownClass(cls):cls.host.destroy()

    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.db=Path(self.tmp.name)/'test.db'
        self.host.store=Store(self.db);self.windows=[]

    def tearDown(self):
        for win in self.windows:
            if win.winfo_exists():win.destroy()
        self.tmp.cleanup()

    def review(self,posts=None,key='test'):
        win=CommentReview(self.host,{'posts':posts or [{'username':'u','text':'hn ko mưa'}]},lambda _:None,draft_key=key)
        win.withdraw();self.windows.append(win);return win

    def save_word(self,win,key,meaning):
        win.vocab_key.delete(0,'end');win.vocab_key.insert(0,key)
        win.vocab_meaning.delete(0,'end');win.vocab_meaning.insert(0,meaning)
        win.save_vocabulary()

    def test_save_applies_now_and_is_remembered_after_reopen(self):
        win=self.review();self.save_word(win,' HN ','Hà Nội')
        self.assertEqual(win.rows[0]['spoken'].get('1.0','end-1c'),'Hà Nội không mưa')
        self.assertEqual(Store(self.db).get_setting('speech_replacements'),{'hn':'Hà Nội'})
        fresh=self.review([{'username':'u','text':'HN ko lạnh'}],key='new_source')
        self.assertEqual(fresh.rows[0]['spoken'].get('1.0','end-1c'),'Hà Nội không lạnh')

    def test_update_meaning_refreshes_auto_drafts_without_changing_manual_text(self):
        win=self.review([{'username':'u','text':'hn ko mưa'},{'username':'v','text':'hn ko mưa'}])
        win.rows[1]['spoken'].delete('1.0','end');win.rows[1]['spoken'].insert('1.0','Hôm nay trời không mưa')
        self.save_word(win,'hn','Hà Nội');self.save_word(win,'HN','hôm nay')
        self.assertEqual(win.rows[0]['spoken'].get('1.0','end-1c'),'hôm nay không mưa')
        self.assertEqual(win.rows[1]['spoken'].get('1.0','end-1c'),'Hôm nay trời không mưa')
        reopened=self.review()
        self.assertEqual(reopened.rows[0]['spoken'].get('1.0','end-1c'),'hôm nay không mưa')
        self.assertEqual(reopened.rows[1]['spoken'].get('1.0','end-1c'),'Hôm nay trời không mưa')

    def test_silent_and_read_original_are_preserved(self):
        win=self.review([{'username':'u','text':'hn ko mưa'},{'username':'v','text':'hn ko lạnh','spoken':''}])
        win.regenerate(0,original=True);self.save_word(win,'hn','Hà Nội')
        self.assertEqual(win.rows[0]['spoken'].get('1.0','end-1c'),'hn ko mưa')
        self.assertEqual(win.rows[1]['spoken'].get('1.0','end-1c'),'')

    def test_empty_entries_rejected_and_saving_from_another_window_keeps_other_words(self):
        first=self.review();second=self.review(key='second')
        self.save_word(first,'','Hà Nội');self.assertEqual(self.host.store.get_setting('speech_replacements',{}),{})
        self.save_word(first,'hn','Hà Nội');self.save_word(second,'nyc','N Y C')
        rules=self.host.store.get_setting('speech_replacements')
        self.assertEqual(rules,{'hn':'Hà Nội','nyc':'N Y C'})
        self.assertEqual(expand_speech('HN, nyc! hnoi',rules),'Hà Nội, N Y C! hnoi')


if __name__=='__main__':unittest.main()
