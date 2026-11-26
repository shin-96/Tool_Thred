"""Review displayed text, inclusion and the exact narration before rendering."""
import copy
import hashlib
import json
import os
import tempfile
import threading
from pathlib import Path
from tkinter import filedialog, messagebox

import customtkinter as ctk

from .comment_filter import auto_pick, is_ad
from .speech_text import abbreviation_hints, expand_speech, speech_for_post


class CommentReview(ctk.CTkToplevel):
    def __init__(self, app, data, on_save, options=None, draft_key=None):
        super().__init__(app)
        self.app=app;self.on_save=on_save;self.options=options or {};self.rows=[]
        self.data=copy.deepcopy(data);self.posts=self.data.get('posts',[])
        self.draft_key='review_'+hashlib.sha256(str(draft_key or data.get('url','project')).encode()).hexdigest()
        saved=app.store.get_setting(self.draft_key)
        if saved:self.data=saved;self.posts=saved['posts']
        self.dictionary=app.store.get_setting('speech_replacements',{})
        self.title('Duyệt comment & sửa lời đọc');self.geometry(f'{min(1040,self.winfo_screenwidth()-80)}x{min(800,self.winfo_screenheight()-100)}');self.minsize(760,520);self.transient(app)
        app.heading(self,'Duyệt nội dung trước khi tạo video',
                    'Lời đọc bên phải là nội dung giọng sẽ đọc. Bạn sửa trực tiếp để quyết định nghĩa từ viết tắt. Dấu (?) chỉ từ có nhiều nghĩa; bộ lọc chỉ gợi ý, bạn có thể chọn lại mọi câu.')
        bar=ctk.CTkFrame(self,fg_color='transparent');bar.pack(fill='x',padx=10)
        app.button(bar,'Gợi ý chọn câu hài',self.auto_select,width=145)
        app.button(bar,'Chọn tất cả',lambda:self.select_all(True),width=105)
        app.button(bar,'Từ điển riêng',self.edit_dictionary,width=125)
        app.button(bar,'Khôi phục nháp',self.restore,width=125)
        self.counter=ctk.CTkLabel(bar,text='');self.counter.pack(side='right',padx=8)
        ai_bar=ctk.CTkFrame(self,fg_color='transparent');ai_bar.pack(fill='x',padx=10)
        self.ai_labels={}
        self.ai_menu=ctk.CTkOptionMenu(ai_bar,values=['Chưa cấu hình AI'],width=230,command=self._ai_chosen)
        self.ai_menu.pack(side='left',padx=(0,6),pady=4)
        app.button(ai_bar,'AI sửa lời đọc',self.ai_correct,width=135)
        app.button(ai_bar,'Cấu hình AI',self.edit_ai_config,width=115)
        self.ai_status=ctk.CTkLabel(ai_bar,text='AI sửa chính tả + mở rộng viết tắt theo ngữ cảnh, tự học từ mới vào từ điển riêng. Lời đọc sửa tay không bị đụng.',anchor='w',text_color='#9eb8ac')
        self.ai_status.pack(side='left',padx=8)
        self.refresh_ai_menu()
        vocabulary=ctk.CTkFrame(self);vocabulary.pack(fill='x',padx=10,pady=(6,0))
        vocabulary.grid_columnconfigure(0,weight=1);vocabulary.grid_columnconfigure(1,weight=2)
        ctk.CTkLabel(vocabulary,text='Từ viết tắt',anchor='w').grid(row=0,column=0,sticky='ew',padx=10,pady=(6,0))
        ctk.CTkLabel(vocabulary,text='Nghĩa / cách đọc',anchor='w').grid(row=0,column=1,sticky='ew',padx=6,pady=(6,0))
        self.vocab_key=ctk.CTkEntry(vocabulary,placeholder_text='Ví dụ: đt');self.vocab_key.grid(row=1,column=0,sticky='ew',padx=10,pady=4)
        self.vocab_meaning=ctk.CTkEntry(vocabulary,placeholder_text='Ví dụ: điện thoại');self.vocab_meaning.grid(row=1,column=1,sticky='ew',padx=6,pady=4)
        ctk.CTkButton(vocabulary,text='Lưu / cập nhật từ',width=155,command=self.save_vocabulary).grid(row=1,column=2,padx=10,pady=4)
        self.vocab_status=ctk.CTkLabel(vocabulary,text=f'Đã nhớ {len(self.dictionary)} từ riêng. Lần sau tự áp dụng; lời đọc sửa tay được giữ nguyên.',anchor='w',wraplength=900,text_color='#9eb8ac')
        self.vocab_status.grid(row=2,column=0,columnspan=3,sticky='ew',padx=10,pady=(0,6))
        for entry in (self.vocab_key,self.vocab_meaning):entry.bind('<Return>',lambda _:self.save_vocabulary())
        foot=ctk.CTkFrame(self);foot.pack(side='bottom',fill='x',padx=10,pady=10)
        app.button(foot,'Thêm comment',self.add,width=130)
        app.button(foot,'Lưu nháp',self.save_draft,width=100)
        app.button(foot,'Xuất dự án JSON',self.export_json,width=140)
        ctk.CTkButton(foot,text='LƯU & DÙNG NỘI DUNG',command=self.commit,width=220).pack(side='right',padx=8,pady=8)
        self.frame=ctk.CTkScrollableFrame(self);self.frame.pack(fill='both',expand=True,padx=10,pady=5)
        if not self.data.get('reviewed'):
            picked=auto_pick(self.posts,int(self.options.get('max_posts',8))) if self.options.get('funny_only') else {id(p) for p in self.posts}
            for i,p in enumerate(self.posts):p['_included']=i==0 or id(p) in picked
        self.draw()
        self.protocol('WM_DELETE_WINDOW',self.close_review)

    def capture(self):
        for p,row in zip(self.posts,self.rows):
            p['username']=row['name'].get().strip().lstrip('@')
            p['text']=row['text'].get('1.0','end-1c').strip()
            p['spoken']=row['spoken'].get('1.0','end-1c').strip()
            p['speech_mode']='auto' if row['automatic'] and p['spoken']==row['baseline'] else 'manual'
            p['_included']=bool(row['check'].get())

    def recount(self):
        self.counter.configure(text=f"{sum(bool(r['check'].get()) for r in self.rows)} / {len(self.posts)} câu")

    def draw(self):
        for child in self.frame.winfo_children():child.destroy()
        self.rows=[]
        for i,p in enumerate(self.posts):
            card=ctk.CTkFrame(self.frame);card.pack(fill='x',padx=4,pady=6)
            top=ctk.CTkFrame(card,fg_color='transparent');top.pack(fill='x',padx=10,pady=6)
            check=ctk.CTkCheckBox(top,text='Bài gốc' if i==0 else f'Comment {i}',width=120,command=self.recount);check.pack(side='left')
            if p.get('_included',True):check.select()
            if i==0:check.select();check.configure(state='disabled')
            name=ctk.CTkEntry(top,width=170);name.insert(0,p.get('username','user'));name.pack(side='left',padx=8)
            if i:
                self.app.button(top,'↑',lambda i=i:self.move(i,-1),width=32)
                self.app.button(top,'↓',lambda i=i:self.move(i,1),width=32)
            flag='Nghi quảng cáo / có link — có thể chọn giữ' if is_ad(p.get('text','')) else ''
            ctk.CTkLabel(top,text=flag,text_color='#e8b481').pack(side='right')
            cols=ctk.CTkFrame(card,fg_color='transparent');cols.pack(fill='x',padx=10)
            cols.grid_columnconfigure((0,1),weight=1,uniform='text')
            for col,label in enumerate(('Nội dung hiển thị trên video','Lời đọc chính xác · để trống = im lặng')):
                ctk.CTkLabel(cols,text=label,anchor='w').grid(row=0,column=col,sticky='ew',padx=4)
            text=ctk.CTkTextbox(cols,height=90);text.grid(row=1,column=0,sticky='ew',padx=4);text.insert('1.0',p.get('text',''))
            generated=expand_speech(p.get('text',''),self.dictionary)
            automatic=p.get('speech_mode')=='auto' or (p.get('speech_mode')!='manual' and ('spoken' not in p or p['spoken'] is None or p['spoken'].strip()==generated))
            reading=generated if automatic else speech_for_post(p,self.dictionary)
            spoken=ctk.CTkTextbox(cols,height=90);spoken.grid(row=1,column=1,sticky='ew',padx=4);spoken.insert('1.0',reading)
            hints=abbreviation_hints(p.get('text',''),self.dictionary)
            hint_label=ctk.CTkLabel(card,text=' • '.join(hints) or 'Không phát hiện từ viết tắt trong từ điển.',text_color='#e1c680' if hints else '#9eb8ac',wraplength=900,justify='left',anchor='w');hint_label.pack(fill='x',padx=14,pady=3)
            actions=ctk.CTkFrame(card,fg_color='transparent');actions.pack(fill='x',padx=8,pady=(0,5))
            self.app.button(actions,'Gợi ý lại lời đọc',lambda i=i:self.regenerate(i),width=145)
            self.app.button(actions,'Đọc theo chữ gốc',lambda i=i:self.regenerate(i,True),width=145)
            self.app.button(actions,'Nghe thử lời đọc',lambda i=i:self.listen(i),width=145)
            self.rows.append(dict(name=name,text=text,spoken=spoken,check=check,automatic=automatic,baseline=reading,hint=hint_label))
        self.recount()

    def regenerate(self,i,original=False):
        row=self.rows[i];text=row['text'].get('1.0','end-1c')
        reading=text if original else expand_speech(text,self.dictionary)
        row['spoken'].delete('1.0','end');row['spoken'].insert('1.0',reading)
        row['automatic']=not original;row['baseline']=reading.strip()

    def save_vocabulary(self):
        key=self.vocab_key.get().strip().casefold();meaning=self.vocab_meaning.get().strip()
        if not key or not meaning:
            self.vocab_status.configure(text='Nhập đủ từ viết tắt và nghĩa / cách đọc trước khi lưu.',text_color='#e8b481');return
        rules=self.app.store.get_setting('speech_replacements',{})
        rules[key]=meaning
        count=self.apply_dictionary(rules)
        self.vocab_status.configure(text=f'Đã nhớ: {key} → {meaning}. Cập nhật {count} lời đọc tự động; dùng tiếp ở các lần sau.',text_color='#94c7b0')
        self.vocab_key.delete(0,'end');self.vocab_meaning.delete(0,'end');self.vocab_key.focus_set()

    def apply_dictionary(self,rules):
        self.capture();self.app.store.setting('speech_replacements',rules);self.dictionary=rules;count=0
        for p,row in zip(self.posts,self.rows):
            if p['speech_mode']=='auto':
                reading=expand_speech(p['text'],rules)
                if reading!=p['spoken']:
                    row['spoken'].delete('1.0','end');row['spoken'].insert('1.0',reading);count+=1
                p['spoken']=reading;row['baseline']=reading;row['automatic']=True
            hints=abbreviation_hints(p['text'],rules)
            row['hint'].configure(text=' • '.join(hints) or 'Không phát hiện từ viết tắt trong từ điển.',text_color='#e1c680' if hints else '#9eb8ac')
        self.app.store.setting(self.draft_key,self.draft())
        return count

    def select_all(self,value):
        for row in self.rows[1:]:row['check'].select() if value else row['check'].deselect()
        self.recount()

    def auto_select(self):
        self.capture();picked=auto_pick(self.posts,int(self.options.get('max_posts',8)))
        for p,row in zip(self.posts[1:],self.rows[1:]):row['check'].select() if id(p) in picked else row['check'].deselect()
        self.recount()

    def move(self,i,delta):
        j=i+delta
        if j<1 or j>=len(self.posts):return
        self.capture();self.posts[i],self.posts[j]=self.posts[j],self.posts[i];self.draw()

    def add(self):
        self.capture();self.posts.append(dict(username='user',text='Bình luận mới',spoken='Bình luận mới',_included=True));self.draw()

    def draft(self):
        self.capture();data=copy.deepcopy(self.data);data['posts']=copy.deepcopy(self.posts);data['reviewed']=True;return data

    def save_draft(self):
        self.app.store.setting(self.draft_key,self.draft());self.app.notify('Đã lưu bản nháp nội dung và lời đọc trên máy.')

    def restore(self):
        draft=self.app.store.get_setting(self.draft_key)
        if not draft:messagebox.showinfo('Bản nháp','Chưa có bản nháp cho nguồn này.',parent=self);return
        self.data=draft;self.posts=draft['posts'];self.draw()

    def chosen(self):
        data=self.draft();data['posts']=[{k:v for k,v in p.items() if k!='_included'} for p in self.posts if p.get('_included')]
        if not data['posts']:raise ValueError('Chọn ít nhất một bài.')
        if any(not p['text'] or not p['username'] for p in data['posts']):raise ValueError('Tên và nội dung hiển thị không được để trống.')
        return data

    def commit(self):
        try:
            data=self.chosen();self.save_draft();self.on_save(data);self.destroy()
        except Exception as e:messagebox.showerror('Chưa lưu nội dung',str(e),parent=self)

    def export_json(self):
        try:
            data=self.chosen();path=filedialog.asksaveasfilename(parent=self,defaultextension='.json',filetypes=[('Dự án','*.json')])
            if path:Path(path).write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding='utf8')
        except Exception as e:messagebox.showerror('Dự án',str(e),parent=self)

    def close_review(self):
        self.save_draft();self.destroy()

    def edit_dictionary(self):
        win=ctk.CTkToplevel(self);win.title('Từ điển phát âm riêng');win.geometry('620x460');win.transient(self)
        ctk.CTkLabel(win,text='Mỗi dòng: viết tắt = cách đọc. Ví dụ: hn = hôm nay\nTự áp dụng cho lời đọc tự động hiện tại và lần sau. Giữ nguyên lời đọc đã sửa tay.',wraplength=580).pack(padx=12,pady=12)
        box=ctk.CTkTextbox(win);box.pack(fill='both',expand=True,padx=12);box.insert('1.0','\n'.join(f'{k} = {v}' for k,v in self.dictionary.items()))
        def save():
            try:
                rules={}
                for line in box.get('1.0','end').splitlines():
                    if not line.strip():continue
                    key,sep,value=line.partition('=')
                    if not sep or not key.strip() or not value.strip():raise ValueError('Mỗi dòng cần từ viết tắt = cách đọc, không để trống.')
                    rules[key.strip().casefold()]=value.strip()
                count=self.apply_dictionary(rules)
                self.vocab_status.configure(text=f'Đã lưu {len(rules)} từ riêng và cập nhật {count} lời đọc tự động.',text_color='#94c7b0');win.destroy()
            except ValueError as e:messagebox.showerror('Từ điển',str(e),parent=win)
        ctk.CTkButton(win,text='Lưu từ điển',command=save).pack(pady=12)

    # ---------- AI proofreading ----------
    def refresh_ai_menu(self):
        from .text_ai import public_profile
        profiles=self.app.store.get_setting('text_apis',{})
        self.ai_labels={'AI · '+p['name']:pid for pid,p in profiles.items()}
        values=list(self.ai_labels) or ['Chưa cấu hình AI']
        self.ai_menu.configure(values=values)
        default=self.app.store.get_setting('text_ai_default')
        label=next((l for l,pid in self.ai_labels.items() if pid==default),values[0])
        self.ai_menu.set(label)

    def _ai_chosen(self,label):
        pid=self.ai_labels.get(label)
        if pid:self.app.store.setting('text_ai_default',pid)

    def selected_ai_profile(self):
        pid=self.ai_labels.get(self.ai_menu.get())
        profile=self.app.store.get_setting('text_apis',{}).get(pid) if pid else None
        if not profile:raise ValueError('Chưa có cấu hình AI. Bấm "Cấu hình AI" — Pollinations free không cần key, hoặc dán key Groq/Gemini free.')
        from .text_ai import public_profile
        return public_profile(profile)

    def ai_correct(self):
        try:profile=self.selected_ai_profile()
        except Exception as e:self.ai_status.configure(text=str(e),text_color='#e8b481');return
        self.capture()
        targets=[i for i,(p,row) in enumerate(zip(self.posts,self.rows)) if row['automatic'] and p['text'].strip()]
        if not targets:self.ai_status.configure(text='Không có lời đọc tự động nào để AI sửa (các đoạn còn lại đã sửa tay hoặc để im lặng).',text_color='#e8b481');return
        self.ai_status.configure(text=f'Đang gửi {len(targets)} đoạn cho AI sửa…',text_color='#9eb8ac')
        def task():
            try:
                from .text_ai import correct_texts
                items,words=correct_texts([self.posts[i]['text'] for i in targets],profile,self.app.store,self.dictionary)
                self.after(0,lambda:self._ai_apply(targets,items,words))
            except Exception as e:
                self.after(0,lambda:self.ai_status.configure(text=str(e),text_color='#e8b481'))
        threading.Thread(target=task,daemon=True).start()

    def _ai_apply(self,targets,items,words):
        count=0
        for i,fixed in zip(targets,items):
            row=self.rows[i]
            if fixed!=row['spoken'].get('1.0','end-1c').strip():count+=1
            row['spoken'].delete('1.0','end');row['spoken'].insert('1.0',fixed)
            row['baseline']=fixed;row['automatic']=True
            self.posts[i]['spoken']=fixed;self.posts[i]['speech_mode']='auto'
        note=''
        if words:
            rules=dict(self.app.store.get_setting('speech_replacements',{}))
            new={k:v for k,v in words.items() if k not in rules}
            if new:
                rules.update(new);self.app.store.setting('speech_replacements',rules);self.dictionary=rules
                for p,row in zip(self.posts,self.rows):
                    hints=abbreviation_hints(p['text'],rules)
                    row['hint'].configure(text=' • '.join(hints) or 'Không phát hiện từ viết tắt trong từ điển.',text_color='#e1c680' if hints else '#9eb8ac')
                note=f' Học thêm {len(new)} từ viết tắt mới: '+', '.join(f'{k} → {v}' for k,v in sorted(new.items()))+'.'
        self.ai_status.configure(text=f'AI đã sửa {count}/{len(targets)} đoạn lời đọc.{note}',text_color='#94c7b0')
        self.app.store.setting(self.draft_key,self.draft())

    def edit_ai_config(self):
        from .text_ai import PRESETS, save_profile
        profiles=self.app.store.get_setting('text_apis',{})
        current=profiles.get(self.ai_labels.get(self.ai_menu.get(),''),{})
        win=ctk.CTkToplevel(self);win.title('Cấu hình AI sửa lời đọc');win.geometry('640x520');win.transient(self)
        ctk.CTkLabel(win,text='Chọn nhà cung cấp free, dán API key (lưu mã hóa trên máy, không gửi đi nơi khác).\nPollinations free không cần key — thử ngay được (giới hạn khoảng 100 lượt/ngày theo IP). Groq/Gemini/OpenRouter free cần key lấy miễn phí trên trang của họ, hạn mức cao hơn nhiều.',wraplength=600,justify='left').pack(padx=12,pady=10)
        form=ctk.CTkFrame(win,fg_color='transparent');form.pack(fill='x',padx=12)
        form.grid_columnconfigure(1,weight=1)
        def field(row,label,value='',show=None):
            ctk.CTkLabel(form,text=label,anchor='w').grid(row=row,column=0,sticky='w',pady=4)
            e=ctk.CTkEntry(form,show=show) if show else ctk.CTkEntry(form)
            e.grid(row=row,column=1,sticky='ew',pady=4);e.insert(0,value);return e
        preset=ctk.CTkOptionMenu(form,values=list(PRESETS),width=260)
        preset.grid(row=0,column=1,sticky='w',pady=4);preset.set(current.get('preset','Pollinations (free, không cần key)'))
        ctk.CTkLabel(form,text='Nhà cung cấp',anchor='w').grid(row=0,column=0,sticky='w',pady=4)
        name=field(1,'Tên cấu hình',current.get('name',''))
        endpoint=field(2,'Endpoint',current.get('endpoint',''))
        model=field(3,'Model',current.get('model',''))
        key=field(4,'API key (để trống = giữ key cũ)', '',show='•')
        def apply_preset(label):
            url,model_name,_=PRESETS[label]
            for entry,value in ((endpoint,url),(model,model_name)):
                entry.delete(0,'end');entry.insert(0,value)
            if not name.get().strip():name.insert(0,label)
        preset.configure(command=apply_preset)
        if not current:apply_preset(preset.get())
        auto=ctk.CTkCheckBox(win,text='Tự áp dụng AI cho job chưa duyệt trong hàng đợi / chế độ tự động (lỗi AI thì dùng từ điển cũ, không chặn render)')
        auto.pack(padx=12,pady=10,anchor='w')
        if self.app.store.get_setting('text_ai_auto'):auto.select()
        status=ctk.CTkLabel(win,text='',wraplength=600);status.pack(padx=12)
        def save():
            try:
                profile=dict(name=name.get().strip(),preset=preset.get(),endpoint=endpoint.get().strip(),model=model.get().strip())
                pid=save_profile(self.app.store,profile,key.get().strip(),current.get('id'))
                self.app.store.setting('text_ai_default',pid)
                self.app.store.setting('text_ai_auto',bool(auto.get()))
                self.refresh_ai_menu();win.destroy()
            except Exception as e:status.configure(text=str(e),text_color='#e8b481')
        ctk.CTkButton(win,text='Lưu cấu hình AI',command=save).pack(pady=12)

    def listen(self,i):
        text=self.rows[i]['spoken'].get('1.0','end-1c').strip()
        if not text:return
        try:
            options=dict(self.options)
            if not options.get('voice'):
                options.update(voice=self.app.voice_choices[self.app.voice_menu.get()],voice_api=self.app.selected_voice_api(self.app.voice_api_menu.get()),censor_beep=bool(self.app.censor_beep.get()),speech_fallback=bool(self.app.speech_fallback.get()))
        except Exception as e:messagebox.showerror('Giọng đọc',str(e),parent=self);return
        self.app.notify('Đang tạo đoạn nghe thử bằng giọng đã chọn…')
        def task():
            from .render import synthesize_censored
            target=Path(tempfile.gettempdir())/('threadstudio_listen_'+hashlib.sha256((text+str(options)).encode()).hexdigest()[:20]+'.mp3')
            synthesize_censored(text,options['voice'],target,self.app.notify,threading.Event(),options.get('speech_fallback',True),options.get('voice_api'),options.get('censor_beep',True))
            os.startfile(str(target))
        self.app.background(task)
