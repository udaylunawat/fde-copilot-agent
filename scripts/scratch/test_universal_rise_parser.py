#!/usr/bin/env python3
"""
Test Universal Rise 360 AST Parser on Course 08 (P-EGAS-I).
"""
import requests, json, base64, zlib, re, html
from bs4 import BeautifulSoup

def html_to_md(val):
    if not val:
        return ""
    if isinstance(val, dict):
        val = val.get('title') or val.get('text') or val.get('label') or str(val)
    soup = BeautifulSoup(str(val), 'html.parser')
    for code in soup.find_all(['pre', 'code']):
        code.replace_with(f"\n```python\n{code.get_text().strip()}\n```\n")
    for li in soup.find_all('li'):
        li.replace_with(f"\n* {li.get_text().strip()}")
    for h in soup.find_all(['h1', 'h2', 'h3', 'h4', 'h5', 'h6']):
        lvl = int(h.name[1])
        h.replace_with(f"\n\n{'#' * (lvl + 1)} {h.get_text().strip()}\n\n")
    for p in soup.find_all('p'):
        p.replace_with(f"\n\n{p.get_text().strip()}\n\n")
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

def parse_rise_lesson(lesson, course_title):
    title = lesson.get('title', 'Untitled Lesson')
    items = lesson.get('items', [])
    
    md_lines = [
        f"# {title}",
        f"\n**Course:** {course_title}",
        f"**Lesson ID:** `{lesson.get('id', '')}`\n",
        "---\n"
    ]
    
    body_content = []
    for item in items:
        b_md = parse_rise_block(item)
        if b_md:
            body_content.append(b_md)
            
    if not body_content:
        # Check description or learning objectives on lesson
        desc = lesson.get('description') or lesson.get('summary') or ''
        if desc:
            body_content.append(html_to_md(desc))
        else:
            body_content.append("*Module Overview and Section Reference.*")
            
    md_lines.append("\n\n".join(body_content))
    return "\n".join(md_lines)

# Test on P-EGAS-I Lesson 0
session = requests.Session()
code = 'P-EGAS-I'
base_url = f'https://storage.googleapis.com/cloud-training/cls-html5-courses/{code}/content/'
r = session.get(f'{base_url}lib/runtime-data.js')
m = re.search(r'__jsonp\(\s*[\'"][^\'"]+[\'"]\s*,\s*[\'"]([A-Za-z0-9+/=]+)[\'"]\s*\)', r.text)
raw = base64.b64decode(m.group(1))
data = json.loads(zlib.decompress(raw).decode('utf-8', errors='ignore'))

l0 = data['lessons'][0]
parsed_md = parse_rise_lesson(l0, data.get('title'))
print("=== PARSED MARKDOWN FOR LESSON 0 (Course Introduction) ===")
print(parsed_md)
