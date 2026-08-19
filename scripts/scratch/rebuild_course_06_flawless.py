#!/usr/bin/env python3
"""
Rebuilds Course 06 (Craft ADK Agents with Persistent Memories) completely and cleanly:
- Clears out all old stub/broken files
- Extracts all 32 html_bundle lessons from GCS via ql-iframe with full markdown formatting
- Extracts all quizzes (both ql-quiz and gss-knowledge-check widgets) with stems, choices, [x] correct answers, and rationales
- Extracts the 2 hands-on labs with complete instructions and checkpoints
"""
import os
import re
import json
import html
import shutil
import requests
from bs4 import BeautifulSoup

COOKIE_FILE = "/usr/local/google/home/udaylunawat/Desktop/l300/data/cookies.txt"
CURRICULUM_FILE = "/usr/local/google/home/udaylunawat/Desktop/l300/data/detailed_curriculum.json"
TARGET_DIR = "/usr/local/google/home/udaylunawat/Desktop/l300/L300_Course_Markdown/Section_1_Agent_Development/02_Deploy_an_Agent_with_ADK/06_Craft_ADK_Agents_with_Persistent_Memories"

def load_cookies():
    cookies = {}
    with open(COOKIE_FILE, 'r') as f:
        for line in f:
            line = line.strip()
            if line and not line.startswith('#'):
                p = line.split('\t')
                if len(p) >= 7 and 'skills.google' in p[0]:
                    cookies[p[5].strip()] = p[6].strip()
    return cookies

def sanitize_filename(name):
    clean = re.sub(r'[\/\\:\*\?"<>\|\n\r\t]', '_', name)
    clean = re.sub(r'\s+', '_', clean).strip('._')
    return clean[:80] or "untitled"

def html_to_markdown(elem):
    if not elem:
        return ""
    
    # Remove junk
    for s in elem.find_all(['script', 'style', 'nav', 'footer', 'noscript', 'gss-lesson-completion']):
        s.decompose()
        
    # Code blocks
    for pre in elem.find_all('pre'):
        code = pre.get_text()
        pre.replace_with(f"\n\n```python\n{code.strip()}\n```\n\n")
        
    for code in elem.find_all('code'):
        if code.parent and code.parent.name == 'pre':
            continue
        code.replace_with(f"`{code.get_text().strip()}`")

    # Headings
    for h in elem.find_all(['h1', 'h2', 'h3', 'h4', 'h5', 'h6']):
        level = int(h.name[1])
        h_text = h.get_text().strip()
        h.replace_with(f"\n\n{'#' * (level + 1)} {h_text}\n\n")

    # Lists
    for ul in elem.find_all('ul'):
        for li in ul.find_all('li', recursive=False):
            li_text = li.get_text().strip()
            li.replace_with(f"\n* {li_text}")
            
    for ol in elem.find_all('ol'):
        for idx, li in enumerate(ol.find_all('li', recursive=False), 1):
            li_text = li.get_text().strip()
            li.replace_with(f"\n{idx}. {li_text}")

    # Paragraphs
    for p in elem.find_all('p'):
        p_text = p.get_text().strip()
        if p_text:
            p.replace_with(f"\n\n{p_text}\n\n")

    # Blockquotes / Callouts
    for bq in elem.find_all(['blockquote', 'aside', 'div.callout', 'div.note']):
        bq_text = bq.get_text().strip()
        bq_lines = "\n".join(f"> {line}" for line in bq_text.splitlines())
        bq.replace_with(f"\n\n{bq_lines}\n\n")

    # Tables
    for tbl in elem.find_all('table'):
        rows = tbl.find_all('tr')
        if not rows:
            continue
        md_table = []
        for r_idx, r in enumerate(rows):
            cols = [td.get_text().strip().replace('\n', ' ') for td in r.find_all(['td', 'th'])]
            if cols:
                md_table.append(f"| {' | '.join(cols)} |")
                if r_idx == 0:
                    md_table.append(f"| {' | '.join(['---'] * len(cols))} |")
        if md_table:
            tbl.replace_with("\n\n" + "\n".join(md_table) + "\n\n")

    text = elem.get_text()
    text = re.sub(r'\n{3,}', '\n\n', text).strip()
    return text

def parse_gss_knowledge_check(tag, quiz_url, course_title, quiz_title):
    try:
        config_str = html.unescape(tag['serialized-config'])
        data = json.loads(config_str)
        questions_raw = data[0][2]
        
        md_lines = [
            f"# Quiz: {quiz_title}",
            f"\n**Course:** {course_title}",
            f"**Source:** {quiz_url}",
            f"**Total Questions:** {len(questions_raw)}\n",
            "---\n"
        ]
        
        for q_idx, q_entry in enumerate(questions_raw, 1):
            q_payload = q_entry[1]
            stem = q_payload[0]
            options = q_payload[1]
            
            md_lines.append(f"### Question {q_idx}")
            md_lines.append(f"**{stem.strip()}**\n")
            
            for opt in options:
                opt_text = opt[0].strip()
                rationale = opt[1].strip()
                is_correct = bool(opt[2] == 1)
                
                check = "[x]" if is_correct else "[ ]"
                label = " *(Correct Answer)*" if is_correct else ""
                md_lines.append(f"* {check} {opt_text}{label}")
                if rationale:
                    md_lines.append(f"  > 💡 **Rationale:** {rationale}")
            md_lines.append("\n---\n")
            
        return "\n".join(md_lines)
    except Exception as e:
        return f"# Quiz: {quiz_title}\n\nError parsing quiz data: {e}"

def process_ql_quiz(quiz_tag, quiz_url, course_title, quiz_title):
    quiz_data = json.loads(html.unescape(quiz_tag['quizversion']))
    resp_data = {}
    if quiz_tag.get('quizresponse'):
        resp_data = json.loads(html.unescape(quiz_tag['quizresponse']))
        
    items = quiz_data.get('quizItems', [])
    user_responses = {str(ir.get('quizItemId')): ir for ir in resp_data.get('itemResponses', [])}
    
    md_lines = [
        f"# Quiz: {quiz_title}",
        f"\n**Course:** {course_title}",
        f"**Source:** {quiz_url}",
        f"**Total Questions:** {len(items)}\n",
        "---\n"
    ]
    
    for q_idx, q in enumerate(items, 1):
        q_id = str(q.get('id'))
        stem = q.get('stem', '')
        options = q.get('options', q.get('choiceItems', []))
        global_explanation = q.get('explanation', '')
        user_res = user_responses.get(q_id, {})
        selected_choice = str(user_res.get('choiceId', ''))
        
        soup_stem = BeautifulSoup(str(stem), 'html.parser')
        stem_text = soup_stem.get_text().strip()
        
        md_lines.append(f"### Question {q_idx}")
        md_lines.append(f"**{stem_text}**\n")
        
        for opt in options:
            opt_id = str(opt.get('id'))
            opt_title = opt.get('title') or opt.get('text') or ''
            soup_opt = BeautifulSoup(str(opt_title), 'html.parser')
            opt_text = soup_opt.get_text().strip()
            
            is_correct = opt.get('isAnswer', False) or opt.get('isCorrect', False)
            rationale = opt.get('rationale') or ''
            
            check = "[ ]"
            label = ""
            if is_correct:
                check = "[x]"
                label = " *(Correct Answer)*"
            elif opt_id == selected_choice:
                check = "[x]"
                label = " *(Selected)*"
                
            md_lines.append(f"* {check} {opt_text}{label}")
            if rationale and 'Not quite' not in rationale:
                md_lines.append(f"  > 💡 **Rationale:** {BeautifulSoup(str(rationale), 'html.parser').get_text().strip()}")
                
        if global_explanation:
            md_lines.append(f"\n**Explanation:**\n{BeautifulSoup(str(global_explanation), 'html.parser').get_text().strip()}")
        md_lines.append("\n---\n")
        
    return "\n".join(md_lines)

def main():
    session = requests.Session()
    session.cookies.update(load_cookies())
    session.headers.update({
        'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/151.0.0.0 Safari/537.36'
    })
    
    with open(CURRICULUM_FILE) as f:
        courses = json.load(f)
        
    c1746 = [c for c in courses if 'Craft ADK Agents' in c.get('title', '') or '1746' in str(c)][0]
    sub_items = c1746['sub_items']
    course_title = c1746.get('title')
    
    print(f"Purging existing directory and cleanly rebuilding Course 06 '{course_title}'...")
    if os.path.exists(TARGET_DIR):
        shutil.rmtree(TARGET_DIR)
    os.makedirs(TARGET_DIR, exist_ok=True)
    
    total_saved = 0
    for idx, act in enumerate(sub_items, 1):
        stitle = act.get('sub_title')
        stype = act.get('sub_type')
        surl = act.get('sub_url')
        module_title = act.get('module_title', '')
        
        if not surl or stype in ['credential', 'survey']:
            continue
            
        r = session.get(surl, timeout=20)
        if r.status_code != 200:
            print(f"[{idx:02d}] ❌ Failed to GET {surl} ({r.status_code})")
            continue
            
        soup = BeautifulSoup(r.text, 'html.parser')
        
        # 1. Check for ql-quiz directly in page
        quiz_tag = soup.find('ql-quiz')
        if quiz_tag and quiz_tag.get('quizversion'):
            quiz_name = f"Quiz_{idx:02d}_{sanitize_filename(stitle)}.md"
            q_md = process_ql_quiz(quiz_tag, surl, course_title, f"{stitle} ({module_title})")
            out_path = os.path.join(TARGET_DIR, quiz_name)
            with open(out_path, 'w', encoding='utf-8') as qf:
                qf.write(q_md)
            print(f"[{idx:02d}] ✅ Saved QL Quiz: {quiz_name}")
            total_saved += 1
            continue
            
        # 2. Check for Lab
        if stype == 'lab':
            drawer = soup.find('ql-drawer-content') or soup.find('div', class_='lab-content')
            if drawer:
                md_content = html_to_markdown(drawer)
                lab_name = f"Lab_{idx:02d}_{sanitize_filename(stitle)}.md"
                out_path = os.path.join(TARGET_DIR, lab_name)
                lab_lines = [
                    f"# Lab: {stitle}",
                    f"\n**Course:** {course_title}",
                    f"**Chapter:** {module_title}",
                    f"**Source:** {surl}\n",
                    "---\n",
                    md_content
                ]
                with open(out_path, 'w', encoding='utf-8') as lf:
                    lf.write("\n".join(lab_lines))
                print(f"[{idx:02d}] ✅ Saved Lab: {lab_name} ({len(md_content):,} chars)")
                total_saved += 1
                continue

        # 3. Check for GCS iframe (html_bundle lesson or widget quiz)
        ql_iframe = soup.find(['ql-iframe', 'iframe'])
        if ql_iframe and ql_iframe.get('src'):
            gcs_url = ql_iframe['src']
            gr = requests.get(gcs_url, timeout=20)
            if gr.status_code == 200:
                gsoup = BeautifulSoup(gr.text, 'html.parser')
                
                # Check for gss-knowledge-check widget
                gss_quiz = gsoup.find('gss-knowledge-check')
                if gss_quiz and gss_quiz.get('serialized-config'):
                    quiz_name = f"Quiz_{idx:02d}_{sanitize_filename(stitle)}.md"
                    q_md = parse_gss_knowledge_check(gss_quiz, surl, course_title, f"{stitle} ({module_title})")
                    out_path = os.path.join(TARGET_DIR, quiz_name)
                    with open(out_path, 'w', encoding='utf-8') as qf:
                        qf.write(q_md)
                    print(f"[{idx:02d}] ✅ Saved GSS Knowledge Check: {quiz_name}")
                    total_saved += 1
                    continue
                    
                body = gsoup.find('body')
                if body:
                    h1 = body.find('h1')
                    heading = h1.get_text().strip() if h1 else stitle
                    if h1:
                        h1.decompose()
                        
                    md_body = html_to_markdown(body)
                    doc_lines = [
                        f"# {heading}",
                        f"\n**Course:** {course_title}",
                        f"**Chapter:** {module_title}",
                        f"**Source:** {surl}\n",
                        "---\n",
                        md_body
                    ]
                    doc_name = f"{idx:02d}_{sanitize_filename(stitle)}.md"
                    out_path = os.path.join(TARGET_DIR, doc_name)
                    with open(out_path, 'w', encoding='utf-8') as df:
                        df.write("\n".join(doc_lines))
                    print(f"[{idx:02d}] ✅ Saved GCS Lesson: {doc_name} ({len(md_body):,} chars)")
                    total_saved += 1
                    continue
        else:
            print(f"[{idx:02d}] ⚠️ Unknown item format for {stitle} ({surl})")

    print(f"\n🎉 Rebuild Complete! Saved {total_saved} complete documents for Course 06.")

if __name__ == '__main__':
    main()
