import hashlib
import json
import re
import subprocess
import sys
import threading
from pathlib import Path
from urllib.parse import urlsplit

from playwright.sync_api import sync_playwright
import requests
from bs4 import BeautifulSoup
from .render import ROOT, Cancelled, probe, run

EXTRACT = r"""() => {
 const result=[], seen=new Set();
 const canonical = href => (href.match(/\/@[^/]+\/post\/[\w-]+/)||[])[0] || href;
 for(const a of document.querySelectorAll('a[href*="/post/"]')) {
  const href=a.getAttribute('href');
  if(seen.has(href) || !/\/@[^/]+\/post\//.test(href) || !a.querySelector('time')) continue;
  let el=a;
  while(el && !(el.querySelectorAll('button,[role="button"]').length>=4 && new Set(Array.from(el.querySelectorAll('a[href*="/post/"]')).map(x=>canonical(x.getAttribute('href')))).size===1)) el=el.parentElement;
  if(!el) continue;
  const content=Array.from(el.querySelectorAll('[data-pressable-container]')).length;
  const lines=Array.from(el.querySelectorAll('[dir="auto"]')).filter(x=> !x.querySelector('[dir="auto"]')).map(x=>x.innerText.trim()).filter(Boolean);
  const user=(href.match(/\/@([^/]+)/)||[])[1];
  const buttons=Array.from(el.querySelectorAll('button,[role="button"]')).map(x=>(x.getAttribute('aria-label')||x.querySelector('[aria-label]')?.getAttribute('aria-label')||x.querySelector('svg title')?.textContent||'')+' '+x.innerText);
  const dateTxt=(a.innerText||'').trim();
  const text=lines.join('\n').split('\n').map(x=>x.trim()).filter(x=> x!==user && x!==dateTxt && !/^(Thread|[\d.,KMB]+ views|\d+[smhdwy]|[\d.,]+[KMB]?|\d{1,2}\/\d{1,2}\/\d{2,4}|Translate|Author|· Author|AI content|Edited|Replying to.*|Reply to.*)$/.test(x) && x.length>1).join('\n');
  const img=el.querySelector('img');
  let media=null;
  const vid=el.querySelector('video');
  if(vid){const vs=vid.currentSrc||vid.getAttribute('src')||(vid.querySelector('source')?vid.querySelector('source').getAttribute('src'):'')||'';if(/^https:/.test(vs))media={type:'video',url:vs};else if(vid.getAttribute('poster'))media={type:'image',url:vid.getAttribute('poster')};}
  if(!media){
   const pid=(href.split('/post/')[1]||'').split('/')[0];
   const imgs=Array.from(el.querySelectorAll('img')).filter(im=>{
    const a=im.closest('a');const href=a?a.getAttribute('href')||'':'';
    return !!pid && href.includes('/post/'+pid);  // only images linked from THIS post; loose images are banners/previews of other content
   });
   if(imgs.length)media={type:'image',url:imgs[0].src};
  }
  let scoped_src='',scoped_poster='';
  {let sc=a;while(sc){if(sc.querySelector('video')){const links=new Set(Array.from(sc.querySelectorAll('a[href*="/post/"]')).map(x=>canonical(x.getAttribute('href'))));if(links.size>1)sc=null;break;}sc=sc.parentElement;}
   if(sc){const sv=sc.querySelector('video');if(sv){scoped_src=sv.currentSrc||sv.getAttribute('src')||(sv.querySelector('source')?sv.querySelector('source').getAttribute('src'):'')||'';scoped_poster=sv.getAttribute('poster')||'';}}}
  if(!media && !vid && !scoped_src){
   let sc=a;while(sc){const links=new Set(Array.from(sc.querySelectorAll('a[href*="/post/"]')).map(x=>canonical(x.getAttribute('href'))));if(links.size>1){sc=null;break;}if(sc.querySelector('[data-pressable-container]') && sc!==a)break;sc=sc.parentElement;}
   if(sc){const iw=im=>Math.max(im.naturalWidth||0,im.clientWidth||0);const cands=Array.from(sc.querySelectorAll('img')).filter(im=>{if(iw(im)<320)return false;if(im.closest('[data-pressable-container]'))return false;const la=im.closest('a');const lh=la?la.getAttribute('href')||'':'';if(/^\/@[^/]+\/?$/.test(lh))return false;const m=lh.match(/\/post\/([\w-]+)/);return !m || m[1]===pid;}).sort((x,y)=>iw(y)-iw(x));
    if(cands.length)media={type:'image',url:cands[0].src};}
  }
  result.push({username:user,text, url:new URL(href,location.origin).href,date:a.innerText,avatar:img?.src||'',verified:!!el.querySelector('[aria-label="Verified"],svg[title="Verified"]'),stats:buttons.filter(x=>/^(Like|Comment|Repost|Share)/.test(x)),media,has_video:!!(vid||scoped_src||scoped_poster),scoped_src,scoped_poster});
  seen.add(href);
 }
 return result;
}"""


def validate_url(url):
    p = urlsplit(url.strip())
    match=re.fullmatch(r'(/@[^/]+/post/[\w-]+)(?:/media)?/?',p.path)
    if p.scheme != 'https' or p.hostname not in {'threads.com', 'www.threads.com', 'threads.net', 'www.threads.net'} or not match:
        raise ValueError('Nhập link bài đăng https://www.threads.com/@.../post/...')
    return 'https://www.threads.com' + match.group(1)


def metadata_post(html, url):
    soup=BeautifulSoup(html,'html.parser')
    meta={x.get('property'):x.get('content','') for x in soup.select('meta[property^="og:"]')}
    if not meta.get('og:description','').strip() or '/post/' not in meta.get('og:url',''):
        return None
    if re.search(r'/post/([\w-]+)',meta['og:url']).group(1) != re.search(r'/post/([\w-]+)',url).group(1):return None
    post={'username':re.search(r'/@([^/]+)',url).group(1),'text':meta['og:description'].strip(),'url':url,'date':'','avatar':'','stats':[],'verified':False}
    if meta.get('og:video'):post['media']={'type':'video','url':meta['og:video']}
    elif meta.get('og:image'):post['media']={'type':'image','url':meta['og:image']}
    return post


def embed_video(url, session=None):
    """The public /embed page embeds the post's real mp4 URL in plain HTML —
    no login, no player needed. This is the most reliable route when the
    in-page player only exposes a blob source and the post page itself has
    no og:video (verified on real posts: h264 + AAC, full clip)."""
    try:
        r = (session or requests).get(url.rstrip('/') + '/embed', headers={'User-Agent': 'Mozilla/5.0'}, timeout=18)
        if not r.ok:
            return None
        m = re.search(r'https:[^"\'\\ ]+?\.mp4[^"\'\\ ]*', r.text)
        if not m:
            return None
        from html import unescape
        return {'type': 'video', 'url': unescape(m.group(0))}
    except requests.RequestException:
        return None


def og_video(html, url):
    """The public page's og:video points straight at the post's mp4 file even
    when og:description is missing (logged-out view) — a reliable route to the
    real video when the in-page player only exposes a blob/poster."""
    soup = BeautifulSoup(html, 'html.parser')
    tag = soup.select_one('meta[property="og:video"], meta[property="og:video:url"], meta[property="og:video:secure_url"]')
    video = tag.get('content', '').strip() if tag else ''
    if not video.startswith('https://'):
        return None
    return {'type': 'video', 'url': video}


def attach_media(data, log=print):
    """Download post/comment media (image/video) to a local cache and record the file
    path on each post. Posts whose media cannot be downloaded keep no media and render
    with the normal gameplay background."""
    cache = ROOT / 'data' / 'post_media'; cache.mkdir(parents=True, exist_ok=True)
    for post in data.get('posts', []):
        media = post.get('media')
        if not media or not media.get('url'):
            continue
        if media.get('path') and Path(media['path']).is_file():
            continue
        ext = Path(urlsplit(media['url']).path).suffix.lower()
        if ext not in {'.jpg', '.jpeg', '.png', '.webp', '.mp4', '.mov', '.webm'}:
            ext = '.mp4' if media.get('type') == 'video' else '.jpg'
        target = cache / (hashlib.sha1(media['url'].encode()).hexdigest()[:16] + ext)
        if not target.is_file():
            try:
                r = requests.get(media['url'], headers={'User-Agent': 'Mozilla/5.0', 'Referer': 'https://www.threads.com/'}, timeout=25, stream=True)
                r.raise_for_status()
                size = 0
                with open(target, 'wb') as f:
                    for chunk in r.iter_content(262144):
                        size += len(chunk)
                        if size > 80 * 1024 * 1024:
                            raise ValueError('media too large')
                        f.write(chunk)
            except Exception:
                target.unlink(missing_ok=True)
                post.pop('media', None)
                continue
        try:
            streams = probe(target).get('streams', [])
            has_video = any(st.get('codec_type') == 'video' and st.get('codec_name') not in {'png', 'mjpeg', 'bmp', 'webp', 'gif', 'tiff'} for st in streams)  # ffprobe reports still images as video streams too
            if any(st.get('codec_name') == 'gif' for st in streams):
                has_video = True  # a GIF is animation: normalize it like a video below — the renderer cannot -loop a gif file ('Option loop not found')
        except Exception:
            has_video = media.get('type') == 'video'
        if media.get('type') == 'video' and not has_video:
            target.unlink(missing_ok=True); post.pop('media', None); continue  # downloaded file is not really a video
        if media.get('type') != 'video' and has_video:
            media['type'] = 'video'
        if media.get('type') == 'video':
            # Some Threads files are oddly muxed and ffmpeg refuses to loop them
            # ('Operation not permitted'); rewrite once into a plain h264 mp4.
            norm = cache / (target.stem + '.norm.mp4')
            if norm.is_file() and norm.stat().st_size > 0:
                media['path'] = str(norm); continue
            try:
                run(['ffmpeg', '-v', 'error', '-y', '-i', str(target), '-vf', "scale='min(720,iw)':-2", '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-movflags', '+faststart', str(norm)])
                media['path'] = str(norm); continue
            except Exception:
                post.pop('media', None); continue
        media['path'] = str(target)
        log(f"Đã tải {media['type']} đính kèm của @{post['username']}.")
    return data

def _launch_context(p, headless=True, profile=None, viewport=None, log=print):
    """Persistent browser profile: Threads/TikTok cookies survive between runs, so a
    one-time manual login sticks. Tries Google Chrome, then Edge, then Playwright's
    bundled Chromium — installing that Chromium automatically (one-time download)
    when no system browser can be used, so the app never dies on a missing browser."""
    profile = Path(profile) if profile else ROOT / 'data' / 'browser_profile'
    profile.mkdir(parents=True, exist_ok=True)
    kw = {'viewport': viewport or {'width': 1280, 'height': 1000}, 'locale': 'en-US'}
    for channel in ('msedge', 'chrome'):  # Edge first (built into Windows), then Google Chrome
        try:
            return p.chromium.launch_persistent_context(str(profile), channel=channel, headless=headless, **kw)
        except Exception:
            continue
    try:
        return p.chromium.launch_persistent_context(str(profile), headless=headless, chromium_sandbox=False, **kw)
    except Exception:
        pass
    log('Đang tải trình duyệt tích hợp cho app (chỉ tải một lần, khoảng 150 MB)…')
    try:
        for pkg in ('chromium-headless-shell', 'chromium'):  # shell first (headless fetch), full build for visible windows
            subprocess.run([sys.executable, '-m', 'playwright', 'install', pkg], capture_output=True, timeout=900)
    except Exception:
        pass
    try:
        return p.chromium.launch_persistent_context(str(profile), headless=headless, chromium_sandbox=False, **kw)
    except Exception as e:
        raise RuntimeError('Không mở được trình duyệt nào (Chrome, Edge đều lỗi và trình duyệt tích hợp cũng không chạy được). Chi tiết: ' + str(e)[:200])


def open_login_browser(log=print):
    """Open a visible browser on the app's own profile so the user can log in to Threads once."""
    with sync_playwright() as p:
        ctx = _launch_context(p, headless=False)
        try:
            page = ctx.pages[0] if ctx.pages else ctx.new_page()
            page.goto('https://www.threads.com/', wait_until='domcontentloaded', timeout=60000)
            log('Đã mở trình duyệt bằng hồ sơ riêng của app. Hãy đăng nhập Threads trong cửa sổ đó, xong thì đóng cửa sổ trình duyệt lại.')
            while ctx.pages:
                page.wait_for_timeout(600)
        except Exception:
            pass
        finally:
            try:
                ctx.close()
            except Exception:
                pass


def apply_captured_videos(posts, urls):
    """Threads' player streams through blob URLs, so the DOM only exposes a poster
    image. The real file was still fetched over the network: hand the captured .mp4
    URLs, in page order, to the posts that contain a video player."""
    queue = [u for u in urls if '.mp4' in u] + [u for u in urls if '.mp4' not in u]  # direct files first, manifests last
    for post in posts:
        if not queue:
            break
        media = post.get('media') or {}
        if post.get('has_video') and media.get('type') != 'video':
            post['media'] = {'type': 'video', 'url': queue.pop(0)}
    return posts


def resolve_primary_video(primary, probe, captured):
    """The post's <video> can live OUTSIDE the container the text extractor climbs,
    so a page-level probe decides whether the main post has a video at all; the file
    itself comes from the probe's src or from captured network files, in that order."""
    if not primary or not probe or not probe.get('count'):
        return primary
    primary['has_video'] = True
    if (primary.get('media') or {}).get('type') == 'video':
        return primary
    src = probe.get('src') or ''
    if src.startswith('http') and not src.startswith('blob:'):
        primary['media'] = {'type': 'video', 'url': src}
        return primary
    mp4s = [u for u in captured if '.mp4' in u] or list(captured)
    if mp4s:
        primary['media'] = {'type': 'video', 'url': mp4s[0]}
    return primary


def fetch_thread(url, log=print, limit=30, cancel=None):
    url = validate_url(url)
    limit=max(0,min(200,int(limit)))
    fallback=None; ogv=None
    try:
        r=requests.get(url,headers={'User-Agent':'Mozilla/5.0'},timeout=18)
        if r.ok:fallback=metadata_post(r.text,url);ogv=og_video(r.text,url)
    except requests.RequestException:pass
    if not ogv:ogv=embed_video(url)
    if cancel and cancel.is_set():raise Cancelled('Đã hủy lấy nội dung.')
    log('Đang mở Threads và lấy bài viết, bình luận công khai…')
    with sync_playwright() as p:
        browser = _launch_context(p, headless=True)
        try:
            page = browser.pages[0] if browser.pages else browser.new_page()
            captured = []
            def _capture(resp):
                try:
                    ctype = resp.headers.get('content-type', '')
                    if (ctype.startswith('video/') or '.mp4' in resp.url) and resp.url not in captured:
                        captured.append(resp.url)
                except Exception:
                    pass
            page.on('response', _capture)
            def _capture_req(req):
                if ('.mp4' in req.url or '.mpd' in req.url) and req.url not in captured:captured.append(req.url)
            page.on('request', _capture_req)
            page.goto(url, wait_until='domcontentloaded', timeout=60000)
            page.wait_for_timeout(2500)  # let the video player start fetching its file
            try:
                page.locator('a[href*="/post/"] time').first.wait_for(timeout=15000)
            except Exception:
                pass  # page may be slow or walled; the extraction loop below still tries
            posts, seen, stale = [], set(), 0
            for _ in range(12):
                if cancel and cancel.is_set():raise Cancelled('Đã hủy lấy nội dung.')
                found = page.evaluate(EXTRACT)
                old = len(posts)
                for post in found:
                    if post['url'] not in seen and post['text']:
                        seen.add(post['url']); posts.append(post)
                stale = stale + 1 if len(posts) == old else 0
                if stale >= 2 or len(posts) >= limit + 1:
                    break
                page.mouse.wheel(0, 850)
                page.wait_for_timeout(1200)
            try:
                perf = page.evaluate("() => performance.getEntriesByType('resource').map(e => e.name).filter(u => u.includes('.mp4'))")
                for u in perf:
                    if u not in captured:captured.append(u)
                srcs = page.evaluate("() => [...document.querySelectorAll('video')].map(v => v.currentSrc || '').filter(u => u.startsWith('http'))")
                for u in srcs:
                    if u not in captured:captured.append(u)
            except Exception:
                pass
            if captured:
                log(f'Đã bắt được {len(captured)} link video thật từ trang Threads.')
            primary = next((x for x in posts if urlsplit(x['url']).path.rstrip('/') == urlsplit(url).path.rstrip('/')), None)
            for post in posts:
                ssrc = str(post.get('scoped_src') or '')
                if ssrc.startswith('http') and not ssrc.startswith('blob:'):
                    post['media'] = {'type': 'video', 'url': ssrc}
                elif post.get('has_video') and not post.get('media') and post.get('scoped_poster'):
                    post['media'] = {'type': 'image', 'url': post['scoped_poster']}
            probe_info = None
            if primary and primary.get('scoped_src') and str(primary['scoped_src']).startswith('http') and not str(primary['scoped_src']).startswith('blob:'):
                primary['media'] = {'type': 'video', 'url': primary['scoped_src']}
                log('Đã thấy file video ngay trong bài.')
            elif primary and primary.get('scoped_poster'):
                probe_info = {'poster': primary['scoped_poster']}
            if primary and primary.get('has_video') and (primary.get('media') or {}).get('type') != 'video':
                log('Bài có video nhưng chưa bắt được file video thật — sẽ thử tiếp qua trang nhúng của bài.')
            if primary and primary.get('has_video') and (primary.get('media') or {}).get('type') != 'video':
                try:  # the public embed page serves the post's own video as a plain file
                    ep = browser.new_page()
                    embed_hits = []
                    def _cap2(resp):
                        if ('.mp4' in resp.url or '.mpd' in resp.url) and resp.url not in embed_hits:embed_hits.append(resp.url)
                    ep.on('response', _cap2)
                    ep.goto(url.rstrip('/') + '/embed', wait_until='domcontentloaded', timeout=30000)
                    ep.wait_for_timeout(3500)
                    vsrc = ep.evaluate("() => { const v = document.querySelector('video'); return v ? (v.currentSrc || v.getAttribute('src') || '') : ''; }")
                    if vsrc.startswith('http') and not vsrc.startswith('blob:'):
                        embed_hits.insert(0, vsrc)  # the embed page's native player points at the plain file
                    else:
                        ep.evaluate("() => { const v = document.querySelector('video'); if (v) { v.load(); v.play().catch(() => {}); } }")
                        ep.wait_for_timeout(2000)
                        vsrc = ep.evaluate("() => { const v = document.querySelector('video'); return v ? (v.currentSrc || v.getAttribute('src') || '') : ''; }")
                        if vsrc.startswith('http') and not vsrc.startswith('blob:'):
                            embed_hits.insert(0, vsrc)
                    perf2 = ep.evaluate("() => performance.getEntriesByType('resource').map(e => e.name).filter(u => u.includes('.mp4'))")
                    for u in perf2:
                        if u not in embed_hits:embed_hits.append(u)
                    if embed_hits:
                        primary['media'] = {'type': 'video', 'url': embed_hits[0]}
                        log('Đã lấy được file video thật từ trang nhúng của bài.')
                    else:
                        log('Trang nhúng cũng không cho file video — bài này sẽ dùng ảnh bìa của video.')
                    ep.close()
                except Exception:
                    pass
            if primary and ogv and (primary.get('media') or {}).get('type') != 'video':
                primary['media'] = ogv
                log('Đã lấy được file video thật từ trang công khai (og:video / trang nhúng).')
            if primary and primary.get('has_video') and not primary.get('media') and probe_info and probe_info.get('poster'):
                primary['media'] = {'type': 'image', 'url': probe_info['poster']}
            if primary:
                posts.remove(primary)
                if fallback:
                    primary['text']=fallback['text']
                    if fallback.get('media') and (not primary.get('media') or (fallback['media'].get('type')=='video' and primary['media'].get('type')!='video')):
                        primary['media']=fallback['media']
            elif fallback:primary=fallback
            else:raise RuntimeError('Chưa lấy được nội dung bài này. Threads có thể đang bắt đăng nhập trong trình duyệt của app — bấm nút "Đăng nhập Threads" ở tab Tạo hàng loạt, đăng nhập một lần trong cửa sổ trình duyệt hiện ra, rồi thử lại.')
            data = {'url': url, 'posts': [primary] + posts[:limit], 'notice': 'Chỉ lấy bình luận Threads hiển thị công khai; có thể ít hơn số đếm trên bài.'}
            attach_media(data, log)
            log(f"Đã lấy bài gốc và {len(data['posts']) - 1} bình luận công khai.")
            return data
        except Cancelled:raise
        except Exception:
            if not fallback:raise RuntimeError('Chưa lấy được nội dung bài này. Threads có thể đang bắt đăng nhập trong trình duyệt của app — bấm nút "Đăng nhập Threads" ở tab Tạo hàng loạt, đăng nhập một lần trong cửa sổ trình duyệt hiện ra, rồi thử lại.')
            log('Đã lấy bài gốc từ nội dung công khai dự phòng; chưa tải được bình luận. Có thể thử lại sau.')
            if ogv and (fallback.get('media') or {}).get('type')!='video':fallback['media']=ogv
            data={'url':url,'posts':[fallback],'notice':'Nội dung công khai dự phòng; chưa tải được bình luận.'}
            attach_media(data, log)
            return data
        finally:
            browser.close()


def save_project(data, path):
    Path(path).write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding='utf-8')
