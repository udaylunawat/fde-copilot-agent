#!/usr/bin/env python3
"""
Comprehensive, Full-Fidelity Re-Extraction Engine for all Articulate Rise 360 & GCS Course Materials.
Scans all 26 courses, extracts every single block type (multimedia, videos, transcripts, descriptions,
text blocks, accordions, tabs, process steps, tables, flashcards, knowledge checks, and module overviews),
and rebuilds clean, rich, formatted Markdown files across the entire curriculum.
"""
import os
import re
import json
import base64
import zlib
import html
import requests
from bs4 import BeautifulSoup

DATA_DIR = "/usr/local/google/home/udaylunawat/Desktop/l300/data"
MD_ROOT = "/usr/local/google/home/udaylunawat/Desktop/l300/L300_Course_Markdown"
COOKIE_FILE = os.path.join(DATA_DIR, "cookies.txt")
CURRICULUM_FILE = os.path.join(DATA_DIR, "detailed_curriculum.json")

def load_cookies():
    cookies = {}
    if os.path.exists(COOKIE_FILE):
        with open(COOKIE_FILE, 'r') as f:
            for line in f:
                line = line.strip()
                if line and not line.startswith('#'):
                    p = line.split('\t')
                    if len(p) >= 7 and 'skills.google' in p[0]:
                        cookies[p[5].strip()] = p[6].strip()
    return cookies

def get_session():
    session = requests.Session()
    session.cookies.update(load_cookies())
    session.headers.update({
        'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/151.0.0.0 Safari/537.36'
    })
    return session

def sanitize_filename(name):
    clean = re.sub(r'[\/\\:\*\?"<>\|\n\r\t]', '_', name)
    clean = re.sub(r'\s+', '_', clean).strip('._')
    return clean[:80] or "untitled"

def html_to_md(val):
    if not val:
        return ""
    if isinstance(val, dict):
        val = val.get('title') or val.get('text') or val.get('label') or val.get('description') or str(val)
    soup = BeautifulSoup(str(val), 'html.parser')
    
    # Remove junk
    for s in soup.find_all(['script', 'style', 'nav', 'footer']):
        s.decompose()
        
    for pre in soup.find_all('pre'):
        code = pre.get_text()
        pre.replace_with(f"\n\n```python\n{code.strip()}\n```\n\n")
        
    for code in soup.find_all('code'):
        if code.parent and code.parent.name == 'pre':
            continue
        code.replace_with(f"`{code.get_text().strip()}`")

    for h in soup.find_all(['h1', 'h2', 'h3', 'h4', 'h5', 'h6']):
        lvl = int(h.name[1]) + 1
        h.replace_with(f"\n\n{'#' * lvl} {h.get_text().strip()}\n\n")

    for ul in soup.find_all('ul'):
        for li in ul.find_all('li', recursive=False):
            li.replace_with(f"\n* {li.get_text().strip()}")
            
    for ol in soup.find_all('ol'):
        for idx, li in enumerate(ol.find_all('li', recursive=False), 1):
            li.replace_with(f"\n{idx}. {li.get_text().strip()}")

    for p in soup.find_all('p'):
        p_text = p.get_text().strip()
        if p_text:
            p.replace_with(f"\n\n{p_text}\n\n")

    for tbl in soup.find_all('table'):
        rows = tbl.find_all('tr')
        if rows:
            md_table = []
            for r_idx, r in enumerate(rows):
                cols = [td.get_text().strip().replace('\n', ' ') for td in r.find_all(['td', 'th'])]
                if cols:
                    md_table.append(f"| {' | '.join(cols)} |")
                    if r_idx == 0:
                        md_table.append(f"| {' | '.join(['---'] * len(cols))} |")
            if md_table:
                tbl.replace_with("\n\n" + "\n".join(md_table) + "\n\n")

    text = soup.get_text()
    return re.sub(r'\n{3,}', '\n\n', text).strip()

def parse_rise_block(block):
    lines = []
    btype = block.get('type')
    
    # 1. Text & Headings
    if btype in ['text', 'heading', 'subheading', 'paragraph']:
        if block.get('heading'):
            lines.append(f"\n## {html_to_md(block['heading'])}\n")
        if block.get('subheading'):
            lines.append(f"\n### {html_to_md(block['subheading'])}\n")
        if block.get('paragraph'):
            lines.append(f"\n{html_to_md(block['paragraph'])}\n")
            
    # 2. Multimedia / Video / Audio
    elif btype in ['multimedia', 'video', 'audio', 'embed']:
        media = block.get('media', {})
        caption = block.get('caption', '')
        desc = block.get('description', '')
        m_url = media.get('url') or media.get('src') or ''
        transcript = media.get('transcript', '')
        
        if caption:
            lines.append(f"\n### 🎬 {html_to_md(caption)}\n")
        if m_url:
            lines.append(f"**Media Source:** [{m_url}]({m_url})\n")
        if desc:
            lines.append(f"{html_to_md(desc)}\n")
        if transcript:
            lines.append(f"\n> 📝 **Video Transcript / Summary:**\n> " + "\n> ".join(transcript.strip().splitlines()) + "\n")
            
    # 3. Statement / Quote
    elif btype in ['statement', 'quote']:
        text = block.get('text') or block.get('statement') or block.get('quote') or ''
        author = block.get('author') or block.get('attribution') or ''
        if text:
            lines.append(f"\n> 💬 **{html_to_md(text)}**")
            if author:
                lines.append(f"> — *{html_to_md(author)}*")
            lines.append("\n")
            
    # 4. Lists
    elif btype in ['list', 'numbered']:
        items = block.get('items', [])
        for idx, item in enumerate(items, 1):
            it_text = item.get('text') or item.get('title') or str(item)
            prefix = f"{idx}." if btype == 'numbered' else "*"
            lines.append(f"{prefix} {html_to_md(it_text)}")
        lines.append("")
        
    # 5. Accordion
    elif btype == 'accordion':
        items = block.get('items', [])
        for item in items:
            title = item.get('title', 'Section')
            desc = item.get('description') or item.get('text') or ''
            lines.append(f"\n#### 🔽 {html_to_md(title)}\n\n{html_to_md(desc)}\n")
            
    # 6. Tabs
    elif btype == 'tabs':
        items = block.get('items', [])
        for item in items:
            title = item.get('title', 'Tab')
            desc = item.get('description') or item.get('text') or ''
            lines.append(f"\n#### 📑 Tab: {html_to_md(title)}\n\n{html_to_md(desc)}\n")
            
    # 7. Process / Timeline
    elif btype in ['process', 'timeline']:
        items = block.get('items', [])
        for idx, item in enumerate(items, 1):
            title = item.get('title', f'Step {idx}')
            desc = item.get('description') or item.get('text') or ''
            lines.append(f"\n#### 🔄 Step {idx}: {html_to_md(title)}\n\n{html_to_md(desc)}\n")
            
    # 8. Flashcards
    elif btype == 'flashcard':
        items = block.get('items', [])
        for idx, item in enumerate(items, 1):
            front = item.get('front', '')
            back = item.get('back', '')
            lines.append(f"\n* **Card {idx} (Front):** {html_to_md(front)}\n  * **Back:** {html_to_md(back)}")
        lines.append("")
        
    # 9. Knowledge Check
    elif btype == 'knowledge-check':
        q_data = block.get('question', {})
        stem = q_data.get('stem') or block.get('stem') or ''
        options = q_data.get('options') or block.get('options') or []
        lines.append(f"\n### ❓ Knowledge Check\n**{html_to_md(stem)}**\n")
        for opt in options:
            opt_title = opt.get('title') or opt.get('text') or ''
            is_correct = opt.get('isCorrect') or opt.get('isAnswer') or False
            check = "[x]" if is_correct else "[ ]"
            label = " *(Correct Answer)*" if is_correct else ""
            lines.append(f"* {check} {html_to_md(opt_title)}{label}")
        lines.append("")
        
    # 10. Table
    elif btype == 'table':
        tbl_data = block.get('table', {}) or block.get('data', {})
        rows = tbl_data.get('rows', [])
        if rows:
            for r_idx, r in enumerate(rows):
                cols = [html_to_md(c).replace('\n', ' ') for c in r.get('cells', [])]
                if cols:
                    lines.append(f"| {' | '.join(cols)} |")
                    if r_idx == 0:
                        lines.append(f"| {' | '.join(['---'] * len(cols))} |")
            lines.append("")
            
    # 11. Generic recursive container (blocks)
    elif btype == 'blocks':
        sub_items = block.get('items', [])
        for sub in sub_items:
            lines.append(parse_rise_block(sub))
            
    # 12. Fallback for any other fields
    else:
        for k in ['title', 'heading', 'text', 'description', 'body']:
            if block.get(k):
                lines.append(html_to_md(block[k]))
                
    return "\n".join(lines).strip()

def parse_rise_lesson(lesson, course_title, module_title=""):
    title = lesson.get('title', 'Untitled Lesson')
    items = lesson.get('items', [])
    
    md_lines = [
        f"# {title}",
        f"\n**Course:** {course_title}",
    ]
    if module_title:
        md_lines.append(f"**Module:** {module_title}")
    md_lines.append(f"**Lesson ID:** `{lesson.get('id', '')}`\n")
    md_lines.append("---\n")
    
    body_content = []
    for item in items:
        b_md = parse_rise_block(item)
        if b_md:
            body_content.append(b_md)
            
    if not body_content:
        desc = lesson.get('description') or lesson.get('summary') or ''
        if desc:
            body_content.append(html_to_md(desc))
        else:
            body_content.append(f"*Overview and section outline for {title}.*")
            
    md_lines.append("\n\n".join(body_content))
    return "\n".join(md_lines)

def decode_course_data_from_html(html_text):
    for m in re.finditer(r'window\.courseData\s*=\s*\"(.*?)\";', html_text):
        try:
            raw = base64.b64decode(m.group(1))
            try:
                return json.loads(zlib.decompress(raw, zlib.MAX_WBITS | 32).decode('utf-8', errors='ignore'))
            except Exception:
                try:
                    return json.loads(zlib.decompress(raw).decode('utf-8', errors='ignore'))
                except Exception:
                    return json.loads(raw.decode('utf-8', errors='ignore'))
        except Exception:
            pass
    return None

def main():
    session = get_session()
    with open(CURRICULUM_FILE) as f:
        courses = json.load(f)

    print(f"🚀 Starting comprehensive re-extraction across {len(courses)} courses...")

    total_updated = 0

    for c_idx, c in enumerate(courses, 1):
        c_title = c.get('title')
        # Skip course 06 which we already rebuilt with 100% fidelity
        if "Craft ADK Agents with Persistent Memories" in c_title:
            continue
            
        sub_items = c.get('sub_items', [])
        link_items = [it for it in sub_items if it.get('sub_type') in ['link', 'document'] and it.get('sub_url')]
        if not link_items:
            continue

        print(f"\n[{c_idx:02d}] Auditing Course: {c_title} ({len(link_items)} document items)...")
        
        # Locate local directory for this course
        # Search for folder matching course title in MD_ROOT
        c_dir = None
        for root, dirs, files in os.walk(MD_ROOT):
            for d in dirs:
                if sanitize_filename(c_title).lower() in d.lower() or f"{c_idx:02d}" in d:
                    c_dir = os.path.join(root, d)
                    break
            if c_dir:
                break
                
        if not c_dir:
            print(f"   [!] Local folder not found for {c_title}")
            continue

        # Fetch first document page to get window.courseData
        course_data_map = {}
        for it in link_items:
            surl = it.get('sub_url')
            stitle = it.get('sub_title')
            try:
                r = session.get(surl, timeout=20)
                if r.status_code == 200:
                    cdata = decode_course_data_from_html(r.text)
                    if cdata and 'lessons' in cdata:
                        for l in cdata['lessons']:
                            l_id = l.get('id')
                            l_title = l.get('title')
                            if l_id and l_id not in course_data_map:
                                course_data_map[l_id] = (l, cdata.get('title', c_title))
                            if l_title and l_title not in course_data_map:
                                course_data_map[l_title] = (l, cdata.get('title', c_title))
                        if len(course_data_map) >= len(link_items):
                            break
            except Exception as e:
                print(f"   Error fetching {surl}: {e}")

        print(f"   Decoded {len(course_data_map)} lesson definitions from Rise courseData.")

        # Re-write local markdown files that were short or missing content
        for f in os.listdir(c_dir):
            if f.endswith('.md') and not f.startswith('Quiz_') and not f.startswith('Lab_') and f != 'README.md':
                f_path = os.path.join(c_dir, f)
                sz = os.path.getsize(f_path)
                
                # Check if file has lesson ID in it
                with open(f_path, 'r', encoding='utf-8', errors='ignore') as fh:
                    existing_text = fh.read()
                    
                m_id = re.search(r'Lesson ID:\s*`([^`]+)`', existing_text)
                lesson_obj = None
                course_t = c_title
                
                if m_id and m_id.group(1) in course_data_map:
                    lesson_obj, course_t = course_data_map[m_id.group(1)]
                else:
                    # Match by title
                    base_title = re.sub(r'^\d+_', '', f[:-3]).replace('_', ' ')
                    for k, v in course_data_map.items():
                        if isinstance(k, str) and (base_title.lower() in k.lower() or k.lower() in base_title.lower()):
                            lesson_obj, course_t = v
                            break

                if lesson_obj:
                    new_md = parse_rise_lesson(lesson_obj, course_t)
                    if len(new_md) > sz or sz < 400:
                        with open(f_path, 'w', encoding='utf-8') as out_f:
                            out_f.write(new_md)
                        print(f"   -> Updated {f}: {sz}B -> {len(new_md)}B")
                        total_updated += 1

    print(f"\n🎉 Finished re-extraction! Updated {total_updated} lesson files across curriculum.")

if __name__ == '__main__':
    main()
