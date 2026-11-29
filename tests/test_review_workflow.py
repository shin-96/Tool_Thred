import json
import sqlite3
import tempfile
import threading
import time
import unittest
from datetime import datetime, timezone
from pathlib import Path
from unittest.mock import patch

from PIL import Image

from threadstudio.editing import comment_blocks, edit_video, mix_preview_audio, normalize, scene_timeline
from threadstudio.production import ProductionQueue
from threadstudio.render import probe, render, run
from threadstudio.speech_text import abbreviation_hints, expand_speech, speech_for_post, speech_pages
from threadstudio.store import Store
from threadstudio.timing import job_timing, local_stamp


class ReviewedSpeechTests(unittest.TestCase):
    def test_user_reading_is_final_and_blank_means_silent(self):
        self.assertEqual(speech_for_post({'text':'bn ko bt','spoken':'B N không biết'}),'B N không biết')
        self.assertEqual(speech_for_post({'text':'bn ko bt','spoken':''}),'')
        self.assertEqual(expand_speech('hn ko đi, hnay bt',{'hn':'Hà Nội','hnay':'hôm nay','bt':'biết'}),'Hà Nội không đi, hôm nay biết')
        self.assertEqual(expand_speech('nyc',{'nyc':'N Y C'}),'N Y C')
        self.assertEqual(expand_speech('abc abc',{'a':'A'}),'abc abc')

    def test_reviewed_long_comment_is_partitioned_without_repeating(self):
        post={'text':'Nội dung dài','spoken':'Hà Nội hôm nay bình thường và không có vấn đề gì'}
        chunks=[['Trang thứ nhất'],['Trang thứ hai'],['Trang thứ ba']]
        self.assertEqual(' '.join(speech_pages(post,chunks)),post['spoken'])
        self.assertTrue(any('(?)' in hint for hint in abbreviation_hints('bn bt hn')))


class ReviewStoreTests(unittest.TestCase):
    def test_single_export_does_not_start_other_waiting_jobs(self):
        with tempfile.TemporaryDirectory() as tmp:
            store=Store(Path(tmp)/'db');data={'posts':[{'username':'u','text':''}]}
            first=store.add_job('unrelated','source',{},data,tmp)
            chosen=store.add_job('chosen','source',{},data,tmp)
            def renderer(data,output,**kw):Path(output).write_bytes(b'video');return output
            with patch('threadstudio.production.video_metadata',return_value={'duration':1}):
                queue=ProductionQueue(store,renderer=renderer)
                try:
                    queue.start_job(chosen);deadline=time.monotonic()+5
                    while store.job(chosen)['status']!='ready' and time.monotonic()<deadline:time.sleep(.05)
                    self.assertEqual(store.job(chosen)['status'],'ready');self.assertEqual(store.job(first)['status'],'queued')
                finally:queue.shutdown()

    def test_migration_timing_review_and_retry(self):
        with tempfile.TemporaryDirectory() as tmp:
            db=Path(tmp)/'old.db'
            with sqlite3.connect(db) as c:
                c.execute('CREATE TABLE jobs(id TEXT PRIMARY KEY,title TEXT NOT NULL,source TEXT NOT NULL,data TEXT,options TEXT NOT NULL,output TEXT NOT NULL,status TEXT NOT NULL,progress REAL DEFAULT 0,message TEXT DEFAULT "",created TEXT NOT NULL,updated TEXT NOT NULL)')
            c.close()
            store=Store(db);jid=store.add_job('demo','source',{'funny_only':True,'max_posts':1},output_dir=tmp)
            data={'posts':[{'username':'a','text':'bn','spoken':'bạn'},{'username':'b','text':'hn','spoken':'Hà Nội'}]}
            store.save_review(jid,data)
            opts=json.loads(store.job(jid)['options']);self.assertFalse(opts['funny_only']);self.assertEqual(opts['max_posts'],2)
            store.claim();self.assertTrue(store.job(jid)['started'])
            with self.assertRaises(ValueError):store.save_review(jid,data)
            store.update_job(jid,status='failed');self.assertTrue(store.job(jid)['finished'])
            store.retry(jid);self.assertIsNone(store.job(jid)['started']);self.assertIsNone(store.job(jid)['finished'])

    def test_time_display_and_estimate(self):
        self.assertEqual(local_stamp('2026-11-29T00:00:00+00:00'),'29/11/2026 07:00:00')
        job={'status':'rendering','progress':.5,'started':'2026-11-29T00:00:00+00:00','finished':None}
        self.assertEqual(job_timing(job,datetime(2026,11,29,0,1,tzinfo=timezone.utc)),('01:00','~01:00'))

    def test_renamed_video_keeps_project_and_old_names_are_recovered(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);store=Store(root/'db');data={'posts':[{'username':'u','text':'Nội dung thật của bài'}]}
            jid=store.add_job('old','source',{},data,root)
            def renderer(data,output,**kw):
                Path(output).write_bytes(b'video');project=Path(output).with_name(Path(output).stem+'_project');project.mkdir()
                (project/'timeline.json').write_text(json.dumps([{'start':0,'duration':3,'author':'u','text':'test'}]),encoding='utf8')
                return output
            with patch('threadstudio.production.video_metadata',return_value={'duration':3}):
                queue=ProductionQueue(store,renderer=renderer)
                try:queue._work(store.job(jid),threading.Event())
                finally:queue.shutdown()
            video=store.videos()[0];self.assertEqual(len(scene_timeline(video['path'])),1)
            renamed=Path(video['path']);project=renamed.with_name(renamed.stem+'_project')
            project.rename(root/('legacy_'+jid[:8]+'_project'))
            self.assertEqual(len(scene_timeline(renamed)),1)


class CommentMediaWorkflowTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp=tempfile.TemporaryDirectory();cls.root=Path(cls.tmp.name)
        cls.source=cls.root/'base.mp4';cls.image=cls.root/'image.png';cls.audio=cls.root/'tone.wav'
        run(['ffmpeg','-v','error','-y','-f','lavfi','-i','color=c=blue:s=160x284:r=30:d=3','-f','lavfi','-i','sine=frequency=220:duration=3','-t','3','-c:v','libx264','-threads','2','-preset','ultrafast','-pix_fmt','yuv420p','-c:a','aac',cls.source])
        run(['ffmpeg','-v','error','-y','-f','lavfi','-i','sine=frequency=880:duration=1',cls.audio])
        Image.new('RGB',(80,80),'red').save(cls.image)
        project=cls.root/'base_project';project.mkdir()
        cls.timeline=[{'post_index':0,'page':0,'start':0,'duration':1,'author':'op','text':'Bài gốc'},
                      {'post_index':1,'page':0,'start':1,'duration':1,'author':'u','text':'Comment trang 1'},
                      {'post_index':1,'page':1,'start':2,'duration':1,'author':'u','text':'Comment trang 2'}]
        (project/'timeline.json').write_text(json.dumps(cls.timeline),encoding='utf8')

    @classmethod
    def tearDownClass(cls):cls.tmp.cleanup()

    def test_comment_media_reexport_and_audio_preview_share_duration(self):
        items=[{'path':str(self.image),'mode':'insert','start':1,'duration':1,'comment_key':0},
               {'path':str(self.audio),'mode':'audio','start':1,'duration':1,'comment_key':1}]
        normalized,total=normalize(items,3,self.timeline)
        self.assertEqual(normalized[1]['start'],2);self.assertEqual(total,4)
        out=self.root/'edited.mp4';edit_video(self.source,out,items,log=lambda _:None)
        timeline=scene_timeline(out);self.assertEqual(timeline[1]['start'],2)
        self.assertEqual(len(comment_blocks(out)),2)
        preview=self.root/'preview.wav';self.assertTrue(mix_preview_audio(self.source,items,preview))
        self.assertAlmostEqual(float(probe(preview)['format']['duration']),4,delta=.08)
        second=self.root/'edited_again.mp4'
        edit_video(out,second,[{'path':str(self.image),'mode':'overlay','scene':2,'start':0,'duration':.5}],log=lambda _:None)
        self.assertEqual(scene_timeline(second)[1]['start'],2)
        self.assertAlmostEqual(float(probe(second)['format']['duration']),4,delta=.15)

    def test_scene_audio_cannot_leak_into_next_comment(self):
        with self.assertRaises(ValueError):normalize([{'path':str(self.audio),'scene':1,'duration':2}],3,self.timeline)

    def test_render_uses_exact_reading_and_records_comment_identity(self):
        out=self.root/'reviewed.mp4'
        render({'posts':[{'username':'u','text':'bn ko bt','spoken':'B N không biết'}]},out,style='grid',speech=False,log=lambda _:None)
        timeline=scene_timeline(out)
        self.assertEqual(timeline[0]['spoken'],'B N không biết');self.assertEqual(timeline[0]['post_index'],0)


if __name__=='__main__':unittest.main()
