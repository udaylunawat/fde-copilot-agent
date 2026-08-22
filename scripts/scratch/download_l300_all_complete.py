import os
import re
import sys
import json
import html
import zlib
import base64
import shutil
import requests
from bs4 import BeautifulSoup

BASE_DIR = "/usr/local/google/home/udaylunawat/Desktop/l300"
MD_DIR = os.path.join(BASE_DIR, "L300_Course_Markdown")
os.makedirs(MD_DIR, exist_ok=True)

partner_cookies = {}
cookies_file = os.path.join(BASE_DIR, "cookies.txt")
with open(cookies_file, "r", encoding="utf-8") as f:
    for line in f:
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        parts = line.split("\t")
        if len(parts) >= 7 and "skills.google" in parts[0]:
            k = parts[5].strip()
            v = parts[6].strip()
            if k and v:
                partner_cookies[k] = v

print(f"Loaded {len(partner_cookies)} partner cookies.")

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/151.0.0.0 Safari/537.36"
}

session = requests.Session()
session.cookies.update(partner_cookies)
session.headers.update(HEADERS)

def sanitize_filename(name):
    clean = re.sub(r'[\\/*?:"<>|]', "_", name)
    clean = re.sub(r'\s+', "_", clean)
    return clean.strip("._")[:80]

def html_to_md_simple(html_str):
    if not html_str:
        return ""
    soup = BeautifulSoup(html_str, "html.parser")
    
    for pre in soup.find_all("pre"):
        code = pre.get_text()
        pre.replace_with(f"\n\n```bash\n{code.strip()}\n```\n\n")
        
    for code in soup.find_all("code"):
        code.replace_with(f" `{code.get_text().strip()}` ")
        
    for strong in soup.find_all(["strong", "b"]):
        strong.replace_with(f" **{strong.get_text().strip()}** ")
        
    for em in soup.find_all(["em", "i"]):
        em.replace_with(f" *{em.get_text().strip()}* ")
        
    for a in soup.find_all("a", href=True):
        href = a["href"]
        text = a.get_text().strip() or href
        a.replace_with(f" [{text}]({href}) ")
        
    for li in soup.find_all("li"):
        li.replace_with(f"\n* {li.get_text().strip()}")
        
    for h in soup.find_all(["h1", "h2", "h3", "h4", "h5", "h6"]):
        lvl = int(h.name[1])
        h.replace_with(f"\n\n{'#' * lvl} {h.get_text().strip()}\n\n")
        
    for p in soup.find_all("p"):
        p.replace_with(f"\n\n{p.get_text().strip()}\n\n")
        
    text = soup.get_text()
    text = re.sub(r'\n{3,}', '\n\n', text)
    return text.strip()

def fetch_and_decode_rise(index_or_src_url):
    base_match = re.search(r'(https://storage.googleapis.com/[^/]+/[^/]+/[^/]+/content/)', index_or_src_url)
    if not base_match:
        return None
    base_url = base_match.group(1)
    index_url = base_url + 'index.html'
    
    # 1. Try runtime-data.js
    try:
        rd_r = requests.get(base_url + 'runtime-data.js', timeout=10)
        if rd_r.status_code == 200:
            m = re.search(r'__jsonp\([^,]+,\s*\"(.*?)\"\)', rd_r.text)
            if m:
                raw_bytes = base64.b64decode(m.group(1))
                try:
                    return json.loads(zlib.decompress(raw_bytes).decode('utf-8'))
                except:
                    return json.loads(raw_bytes.decode('utf-8'))
    except Exception:
        pass
        
    # 2. Try index.html inline data
    try:
        idx_r = requests.get(index_url, timeout=10)
        if idx_r.status_code == 200:
            m = re.search(r'window\.__riseRuntimeData\s*=\s*\"(?:window\.__jsonp\([^,]+,\s*\\\"|)(.*?)(?:\\\"\)|)\";', idx_r.text)
            if not m:
                m = re.search(r'window\.__riseRuntimeData\s*=\s*\"(.*?)\"', idx_r.text)
            if m:
                payload = m.group(1).replace(r'\"', '"').replace(r'\/', '/')
                m_nested = re.search(r'__jsonp\([^,]+,\s*\"(.*?)\"\)', payload)
                if m_nested:
                    payload = m_nested.group(1)
                raw_bytes = base64.b64decode(payload)
                try:
                    return json.loads(zlib.decompress(raw_bytes).decode('utf-8'))
                except:
                    return json.loads(raw_bytes.decode('utf-8'))
    except Exception:
        pass
    return None

def process_rise_course_data(course_data, course_out_dir, course_title, course_url):
    os.makedirs(course_out_dir, exist_ok=True)
    course = course_data.get("course", {})
    lessons = course.get("lessons", [])
    
    saved_count = 0
    for l_idx, lesson in enumerate(lessons, 1):
        l_title = lesson.get("title", f"Lesson_{l_idx}")
        l_id = lesson.get("id")
        items = lesson.get("items", [])
        
        if not items and l_title.lower() == "introduction":
            continue
            
        md_lines = [
            f"# {l_title}",
            f"\n**Course:** {course_title}",
            f"**Source:** {course_url}",
            f"**Lesson ID:** `{l_id}`\n",
            "---\n"
        ]
        
        for item in items:
            itype = item.get("type")
            heading = item.get("heading")
            paragraph = item.get("paragraph")
            
            if heading:
                md_lines.append(f"## {html_to_md_simple(heading)}\n")
            if paragraph:
                md_lines.append(f"{html_to_md_simple(paragraph)}\n")
                
            if itype == "quote":
                quote_text = item.get("quote", "")
                author = item.get("author", "")
                if quote_text:
                    md_lines.append(f"> {html_to_md_simple(quote_text)}")
                    if author:
                        md_lines.append(f"> \n> — *{author}*\n")
                    else:
                        md_lines.append("\n")
            elif itype == "list":
                list_items = item.get("items", [])
                for li in list_items:
                    li_text = li.get("text") or li.get("paragraph") or str(li)
                    md_lines.append(f"* {html_to_md_simple(li_text)}")
                md_lines.append("\n")
            elif itype == "image":
                img_url = item.get("media", {}).get("url") or item.get("url", "")
                caption = item.get("caption") or item.get("alt", "Course Image")
                if img_url:
                    md_lines.append(f"![{caption}]({img_url})\n")
            elif itype == "interactive":
                inter_items = item.get("items", [])
                for ii in inter_items:
                    ii_title = ii.get("title") or ii.get("heading") or "Item"
                    ii_desc = ii.get("description") or ii.get("paragraph") or ii.get("text") or ""
                    md_lines.append(f"### {html_to_md_simple(ii_title)}\n")
                    if ii_desc:
                        md_lines.append(f"{html_to_md_simple(ii_desc)}\n")
            elif itype == "multimedia":
                code_snippet = item.get("code") or item.get("snippet")
                if code_snippet:
                    lang = item.get("language", "python")
                    md_lines.append(f"```{lang}\n{code_snippet.strip()}\n```\n")
                elif item.get("url"):
                    md_lines.append(f"[Embedded Resource]({item.get('url')})\n")
            elif itype == "divider":
                md_lines.append("---\n")
                
        safe_l_title = sanitize_filename(l_title)
        out_filename = f"{l_idx:02d}_{safe_l_title}.md"
        out_path = os.path.join(course_out_dir, out_filename)
        with open(out_path, "w", encoding="utf-8") as out_f:
            out_f.write("\n".join(md_lines))
        print(f"      -> Saved Rise Lesson: {out_filename} ({len(items)} blocks)")
        saved_count += 1
    return saved_count

def process_quiz(quiz_url, quiz_out_dir, quiz_title, parent_title):
    try:
        os.makedirs(quiz_out_dir, exist_ok=True)
        r = session.get(quiz_url, timeout=15)
        soup = BeautifulSoup(r.text, "html.parser")
        
        quiz_tag = soup.find("ql-quiz")
        if not quiz_tag or not quiz_tag.get("quizversion"):
            print(f"      [!] No ql-quiz found in {quiz_url}")
            return
            
        quiz_data = json.loads(html.unescape(quiz_tag["quizversion"]))
        resp_data = {}
        if quiz_tag.get("quizresponse"):
            resp_data = json.loads(html.unescape(quiz_tag["quizresponse"]))
            
        items = quiz_data.get("quizItems", [])
        user_responses = {str(ir.get("quizItemId")): ir for ir in resp_data.get("itemResponses", [])}
        
        md_lines = [
            f"# Quiz: {quiz_title}",
            f"\n**Course:** {parent_title}",
            f"**Source:** {quiz_url}",
            f"**Total Questions:** {len(items)}\n",
            "---\n"
        ]
        
        for q_idx, q in enumerate(items, 1):
            q_id = str(q.get("id"))
            stem = q.get("stem", "")
            options = q.get("options", [])
            explanation = q.get("explanation", "")
            user_res = user_responses.get(q_id, {})
            selected_choice = str(user_res.get("choiceId", ""))
            
            md_lines.append(f"### Question {q_idx}")
            md_lines.append(f"**{html_to_md_simple(stem)}**\n")
            
            for opt in options:
                opt_id = str(opt.get("id"))
                opt_text = html_to_md_simple(opt.get("text", ""))
                is_correct = opt.get("isCorrect", False)
                
                check = "[ ]"
                label = ""
                if is_correct:
                    check = "[x]"
                    label = " *(Correct Answer)*"
                elif opt_id == selected_choice:
                    check = "[x]"
                    label = " *(Selected)*"
                    
                md_lines.append(f"* {check} {opt_text}{label}")
                
            if explanation:
                md_lines.append(f"\n**Explanation:**\n{html_to_md_simple(explanation)}")
            md_lines.append("\n---\n")
            
        safe_title = sanitize_filename(quiz_title)
        out_filename = f"Quiz_{safe_title}.md"
        out_path = os.path.join(quiz_out_dir, out_filename)
        with open(out_path, "w", encoding="utf-8") as out_f:
            out_f.write("\n".join(md_lines))
        print(f"      -> Saved Quiz: {out_filename} ({len(items)} questions)")
    except Exception as e:
        print(f"      [!] Error processing quiz {quiz_url}: {e}")

def process_lab(lab_url, lab_out_dir, lab_title, parent_title):
    try:
        os.makedirs(lab_out_dir, exist_ok=True)
        r = session.get(lab_url, timeout=15)
        soup = BeautifulSoup(r.text, "html.parser")
        
        lab_content = soup.find("div", class_="lab-content") or soup.find("ql-drawer-content") or soup.find("main")
        if not lab_content:
            print(f"      [!] No lab content found in {lab_url}")
            return
            
        md_content = html_to_md_simple(str(lab_content))
        
        md_lines = [
            f"# Challenge Lab: {lab_title}",
            f"\n**Course:** {parent_title}",
            f"**Source:** {lab_url}\n",
            "---\n\n",
            md_content
        ]
        
        safe_title = sanitize_filename(lab_title)
        out_filename = f"Lab_{safe_title}.md"
        out_path = os.path.join(lab_out_dir, out_filename)
        with open(out_path, "w", encoding="utf-8") as out_f:
            out_f.write("\n".join(md_lines))
        print(f"      -> Saved Lab: {out_filename} ({len(md_content):,} chars)")
    except Exception as e:
        print(f"      [!] Error processing lab {lab_url}: {e}")

def main():
    overview_dir = os.path.join(MD_DIR, "00_Overview")
    os.makedirs(overview_dir, exist_ok=True)
    
    overview_md = [
        "# GEAP L300 Course Syllabus & Overview",
        "\n**Course Name:** GEAP L300 (Google Enterprise Agent Platform)",
        "**Target Audience:** Cloud Architects, AI Solution Engineers, Delivery Partners",
        "**Certification Track:** Gemini Enterprise Agent Development Certified Partner Specialist",
        "**LMS URL:** `https://googleacademy.exceedlms.com/student/collection/1367352/path/3134586/activity/3231162`\n",
        "---\n",
        "## Course Structure & Curriculum Outline\n",
        "### Section 1: Gemini Enterprise Agent Development",
        "* **Module 1: Accelerate Development with Antigravity**",
        "  * Learning Path: `Use Agents to Build Agents` (~6.75 hrs)",
        "  * Challenge Lab: `Accelerate Development with Antigravity` (~1.75 hrs)",
        "* **Module 2: Deploy an Agent with Agent Development Kit (ADK)**",
        "  * Learning Path: `Build and Deploy Agents with Agent Development Kit (ADK)` (~10.75 hrs)",
        "  * Challenge Lab: `Deploy an Agent with Agent Development Kit (ADK)` (~1.5 hrs)",
        "* **Module 3: Deploy, Evaluate and Improve Agent Development Kit Agents**",
        "  * Learning Path: `Agent Evaluation and Hill Climbing` (~10 hrs)",
        "  * Challenge Lab: `Evaluate and Improve Agent Development Kit Agents` (~1.5 hrs)\n",
        "### Section 2: Gemini Enterprise Deployment",
        "* **Module 4: Deploy Gemini Enterprise with Workspace Data & Model Armor**",
        "  * Learning Path: `Prepare and Deliver Gemini Enterprise Deployments` (~21.5 hrs)",
        "  * Challenge Lab: `Deploy Gemini Enterprise with Workspace Data Sources and Model Armor` (~1.5 hrs)",
        "* **Module 5: Add Agents to Gemini Enterprise**",
        "  * Learning Path: `Drive Impact with Agents using Gemini Enterprise` (~5 hrs)",
        "  * Challenge Lab: `Add Agents to Gemini Enterprise` (~1.5 hrs)",
        "* **Module 6: Govern Agent Access with Gemini Enterprise Agent Platform**",
        "  * Learning Path: `Govern, Secure, and Scale the Agent Ecosystem` (~5.5 hrs)",
        "  * Challenge Lab: `Govern Agent Access with Gemini Enterprise Agent Platform` (~2 hrs)\n"
    ]
    with open(os.path.join(overview_dir, "GEAP_L300_Overview.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(overview_md))
    print("Saved Overview document.")

    with open(os.path.join(BASE_DIR, "detailed_curriculum.json")) as f:
        courses = json.load(f)
        
    print(f"\nProcessing {len(courses)} courses from curriculum tree...")
    
    section_map = {
        "Section 1 - Module 1: Accelerate Development with Antigravity": "Section_1_Agent_Development/01_Accelerate_Development_with_Antigravity",
        "Section 1 - Module 2: Deploy an Agent with Agent Development Kit (ADK)": "Section_1_Agent_Development/02_Deploy_an_Agent_with_ADK",
        "Section 1 - Module 3: Deploy Evaluate and Improve Agent Development Kit Agents": "Section_1_Agent_Development/03_Deploy_Evaluate_and_Improve_ADK_Agents",
        "Section 2 - Module 4: Deploy Gemini Enterprise with Workspace Data & Model Armor": "Section_2_Gemini_Enterprise_Deployment/04_Deploy_Gemini_Enterprise_with_Workspace_Data_and_Model_Armor",
        "Section 2 - Module 5: Add Agents to Gemini Enterprise": "Section_2_Gemini_Enterprise_Deployment/05_Add_Agents_to_Gemini_Enterprise",
        "Section 2 - Module 6: Govern Agent Access with Gemini Enterprise Agent Platform": "Section_2_Gemini_Enterprise_Deployment/06_Govern_Agent_Access_with_GEAP",
    }
    
    for c_idx, course in enumerate(courses, 1):
        c_title = course["title"]
        sec_raw = course["section"]
        c_url = course["full_url"]
        sub_items = course.get("sub_items", [])
        
        sec_path = section_map.get(sec_raw, sanitize_filename(sec_raw))
        course_folder = f"{c_idx:02d}_{sanitize_filename(c_title)}"
        out_dir = os.path.join(MD_DIR, sec_path, course_folder)
        os.makedirs(out_dir, exist_ok=True)
        
        print(f"\n[{c_idx:02d}/{len(courses)}] [{sec_raw}] {c_title}")
        print(f"  Directory: {out_dir}")
        
        rise_extracted = False
        
        for sub in sub_items:
            s_title = sub.get("sub_title", "")
            s_type = sub.get("sub_type", "")
            s_url = sub.get("sub_url", "")
            
            if s_type in ["credential", "survey"] or not s_url:
                continue
                
            print(f"    - [{s_type}] {s_title}")
            
            if s_type == "link":
                if not rise_extracted:
                    doc_r = session.get(s_url, timeout=15)
                    doc_soup = BeautifulSoup(doc_r.text, "html.parser")
                    
                    # Search for Rise iframe or button URL
                    rise_src = None
                    iframe = doc_soup.find("ql-iframe") or doc_soup.find("iframe")
                    if iframe and iframe.get("src") and "storage.googleapis.com" in iframe["src"]:
                        rise_src = iframe["src"]
                    if not rise_src:
                        for btn in doc_soup.find_all(["ql-button", "a"]):
                            href = btn.get("href") or ""
                            if "storage.googleapis.com" in href and "cls-html5-courses" in href:
                                rise_src = href
                                break
                                
                    if rise_src:
                        course_json = fetch_and_decode_rise(rise_src)
                        if course_json:
                            count = process_rise_course_data(course_json, out_dir, c_title, c_url)
                            if count > 0:
                                rise_extracted = True
                                
                    if not rise_extracted:
                        content = doc_soup.find("div", class_="lab-content") or doc_soup.find("ql-drawer-content") or doc_soup.find("main")
                        if content:
                            md_text = html_to_md_simple(str(content))
                            safe_sub_title = sanitize_filename(s_title)
                            with open(os.path.join(out_dir, f"{safe_sub_title}.md"), "w", encoding="utf-8") as out_f:
                                out_f.write(f"# {s_title}\n\n**Source:** {s_url}\n\n---\n\n{md_text}")
                            print(f"      -> Saved Doc: {safe_sub_title}.md")
            elif s_type == "quiz":
                process_quiz(s_url, out_dir, s_title, c_title)
            elif s_type in ["lab", "direct_lab", "direct_page"]:
                process_lab(s_url, out_dir, s_title, c_title)

    # Generate master README
    readme_path = os.path.join(MD_DIR, "README.md")
    readme_lines = [
        "# GEAP L300 Course Materials (Complete Offline Markdown Archive)",
        "\nComprehensive offline markdown export for the **Google Enterprise Agent Platform (GEAP) L300** course.",
        "\n**Original LMS URL:** [Starfleet Academy ExceedLMS](https://googleacademy.exceedlms.com/student/collection/1367352/path/3134586/activity/3231162)",
        "**Portal:** [Google Skills for Partners](https://partner.skills.google)\n",
        "---\n",
        "## Table of Contents & Curriculum Map\n",
        f"### 📋 [00. Course Overview & Syllabus](00_Overview/GEAP_L300_Overview.md)\n"
    ]
    
    for root, dirs, files in os.walk(MD_DIR):
        md_files = [f for f in files if f.endswith(".md") and f != "README.md"]
        if md_files:
            rel_dir = os.path.relpath(root, MD_DIR)
            if rel_dir == "00_Overview":
                continue
            readme_lines.append(f"### 📁 `{rel_dir}`")
            for f in sorted(md_files):
                rel_file = os.path.join(rel_dir, f)
                display_name = f.replace(".md", "").replace("_", " ")
                readme_lines.append(f"* [{display_name}]({rel_file})")
            readme_lines.append("")
            
    with open(readme_path, "w", encoding="utf-8") as f:
        f.write("\n".join(readme_lines))
        
    print("\n========================================================")
    print("ALL L300 COURSE CONTENT PERFECTLY GENERATED!")
    print(f"Saved into: {MD_DIR}")
    print(f"Master Index: {readme_path}")
    print("========================================================")

if __name__ == "__main__":
    main()
