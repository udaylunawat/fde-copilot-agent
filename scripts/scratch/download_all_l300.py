import os
import re
import sys
import json
import html
import base64
import requests
from bs4 import BeautifulSoup

BASE_DIR = "/usr/local/google/home/udaylunawat/Desktop/l300"
MD_DIR = os.path.join(BASE_DIR, "L300_Course_Markdown")
os.makedirs(MD_DIR, exist_ok=True)

# 1. Load partner cookies
partner_cookies = {}
cookies_file = os.path.join(BASE_DIR, "cookies.txt")
if os.path.exists(cookies_file):
    with open(cookies_file, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            parts = line.split("\t")
            if len(parts) >= 7 and "skills.google" in parts[0]:
                partner_cookies[parts[5]] = parts[6]

print(f"Loaded {len(partner_cookies)} partner cookies.")

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/151.0.0.0 Safari/537.36"
}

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
    # Clean up duplicate newlines
    text = re.sub(r'\n{3,}', '\n\n', text)
    return text.strip()

def process_rise_course_data(course_data, course_out_dir, course_title, course_url):
    course = course_data.get("course", {})
    lessons = course.get("lessons", [])
    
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
                
            # Handle specific item types
            if itype == "text":
                pass
            elif itype == "quote":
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
                # Accordion / tabs / process / flashcards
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
        print(f"    -> Saved Lesson: {out_filename}")

def process_quiz(quiz_url, quiz_out_dir, quiz_title, parent_title):
    r = requests.get(quiz_url, cookies=partner_cookies, headers=HEADERS)
    soup = BeautifulSoup(r.text, "html.parser")
    
    quiz_tag = soup.find("ql-quiz")
    if not quiz_tag or not quiz_tag.get("quizversion"):
        print(f"    [!] No ql-quiz found in {quiz_url}")
        return
        
    try:
        quiz_data = json.loads(html.unescape(quiz_tag["quizversion"]))
        resp_data = {}
        if quiz_tag.get("quizresponse"):
            resp_data = json.loads(html.unescape(quiz_tag["quizresponse"]))
    except Exception as e:
        print(f"    [!] Error parsing quiz JSON: {e}")
        return
        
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
    print(f"    -> Saved Quiz: {out_filename}")

def process_lab(lab_url, lab_out_dir, lab_title, parent_title):
    r = requests.get(lab_url, cookies=partner_cookies, headers=HEADERS)
    soup = BeautifulSoup(r.text, "html.parser")
    
    lab_content = soup.find("div", class_="lab-content") or soup.find("ql-drawer-content") or soup.find("main")
    if not lab_content:
        print(f"    [!] No lab content found in {lab_url}")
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
    print(f"    -> Saved Lab: {out_filename}")

def main():
    paths = [
        ("Section_1_Agent_Development/01_Accelerate_Development_with_Antigravity", "https://partner.skills.google/paths/3476"),
        ("Section_1_Agent_Development/02_Deploy_an_Agent_with_ADK", "https://partner.skills.google/paths/4144"),
        ("Section_1_Agent_Development/03_Deploy_Evaluate_and_Improve_ADK_Agents", "https://partner.skills.google/paths/4306"),
        ("Section_2_Gemini_Enterprise_Deployment/04_Deploy_Gemini_Enterprise_with_Workspace_Data_and_Model_Armor", "https://partner.skills.google/paths/3575"),
        ("Section_2_Gemini_Enterprise_Deployment/05_Add_Agents_to_Gemini_Enterprise", "https://partner.skills.google/paths/3581"),
        ("Section_2_Gemini_Enterprise_Deployment/06_Govern_Agent_Access_with_GEAP", "https://partner.skills.google/paths/3810"),
    ]
    
    # Save Overview Document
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

    for sec_path, path_url in paths:
        print(f"\n========================================================")
        print(f"PROCESSING PATH: {sec_path} ({path_url})")
        print(f"========================================================")
        
        r = requests.get(path_url, cookies=partner_cookies, headers=HEADERS)
        soup = BeautifulSoup(r.text, "html.parser")
        
        menu = soup.find("ql-contents-menu")
        if not menu or not menu.get("modules"):
            continue
            
        raw_modules = html.unescape(menu["modules"])
        modules = json.loads(raw_modules)
        
        for m_idx, m in enumerate(modules, 1):
            for step in m.get("steps", []):
                for act in step.get("activities", []):
                    act_title = act.get("title", "")
                    act_type = act.get("type", "")
                    act_href = act.get("href", "")
                    if not act_href:
                        continue
                    act_url = f"https://partner.skills.google{act_href}"
                    
                    safe_act_title = sanitize_filename(act_title)
                    act_out_dir = os.path.join(MD_DIR, sec_path, safe_act_title)
                    os.makedirs(act_out_dir, exist_ok=True)
                    
                    print(f"\n  [{act_type.upper()}] {act_title} ({act_url})")
                    
                    if act_type == "course":
                        # Fetch course template page
                        cr = requests.get(act_url, cookies=partner_cookies, headers=HEADERS)
                        csoup = BeautifulSoup(cr.text, "html.parser")
                        cmenu = csoup.find("ql-contents-menu")
                        if cmenu and cmenu.get("modules"):
                            cmodules = json.loads(html.unescape(cmenu["modules"]))
                            rise_extracted = False
                            
                            for cm in cmodules:
                                for cstep in cm.get("steps", []):
                                    for sub in cstep.get("activities", []):
                                        sub_title = sub.get("title", "")
                                        sub_type = sub.get("type", "")
                                        sub_href = sub.get("href", "")
                                        if not sub_href or sub_type in ["credential", "survey"]:
                                            continue
                                        sub_url = f"https://partner.skills.google{sub_href}"
                                        
                                        if sub_type == "link" and not rise_extracted:
                                            # Check if it links to an Articulate Rise package
                                            doc_r = requests.get(sub_url, cookies=partner_cookies, headers=HEADERS)
                                            doc_soup = BeautifulSoup(doc_r.text, "html.parser")
                                            iframe = doc_soup.find("ql-iframe") or doc_soup.find("iframe")
                                            if iframe and iframe.get("src"):
                                                src = iframe["src"]
                                                # Look for runtime-data.js
                                                m_rise = re.search(r'(https://storage.googleapis.com/[^/]+/[^/]+/[^/]+/[^/]+/content/)', src)
                                                if m_rise:
                                                    base_rise = m_rise.group(1)
                                                    rd_url = base_rise + "runtime-data.js"
                                                    rd_r = requests.get(rd_url)
                                                    if rd_r.status_code == 200:
                                                        m_jsonp = re.search(r'__jsonp\([^,]+,\s*\"(.*?)\"\)', rd_r.text)
                                                        if m_jsonp:
                                                            try:
                                                                course_json = json.loads(base64.b64decode(m_jsonp.group(1)).decode('utf-8'))
                                                                process_rise_course_data(course_json, act_out_dir, act_title, act_url)
                                                                rise_extracted = True
                                                            except Exception as e:
                                                                print(f"      [!] Error decoding Rise: {e}")
                                            if not rise_extracted:
                                                # Fallback: extract page body text directly
                                                content = doc_soup.find("div", class_="lab-content") or doc_soup.find("ql-drawer-content") or doc_soup.find("main")
                                                if content:
                                                    md_text = html_to_md_simple(str(content))
                                                    safe_sub_title = sanitize_filename(sub_title)
                                                    with open(os.path.join(act_out_dir, f"{safe_sub_title}.md"), "w", encoding="utf-8") as f:
                                                        f.write(f"# {sub_title}\n\n**Source:** {sub_url}\n\n---\n\n{md_text}")
                                                    print(f"      -> Saved Doc: {safe_sub_title}.md")
                                        elif sub_type == "quiz":
                                            process_quiz(sub_url, act_out_dir, sub_title, act_title)
                                        elif sub_type == "lab":
                                            process_lab(sub_url, act_out_dir, sub_title, act_title)
                    elif act_type == "lab":
                        # Challenge Lab
                        # First check if this lab template page has a child lab link
                        cr = requests.get(act_url, cookies=partner_cookies, headers=HEADERS)
                        csoup = BeautifulSoup(cr.text, "html.parser")
                        cmenu = csoup.find("ql-contents-menu")
                        lab_fetched = False
                        if cmenu and cmenu.get("modules"):
                            cmodules = json.loads(html.unescape(cmenu["modules"]))
                            for cm in cmodules:
                                for cstep in cm.get("steps", []):
                                    for sub in cstep.get("activities", []):
                                        if sub.get("type") == "lab" and sub.get("href"):
                                            sub_url = f"https://partner.skills.google{sub.get('href')}"
                                            process_lab(sub_url, act_out_dir, sub.get("title", act_title), act_title)
                                            lab_fetched = True
                        if not lab_fetched:
                            process_lab(act_url, act_out_dir, act_title, act_title)
                            
    print("\n========================================================")
    print("ALL L300 COURSE PAGES DOWNLOADED AND CONVERTED TO MARKDOWN!")
    print(f"Location: {MD_DIR}")
    print("========================================================")

if __name__ == "__main__":
    main()
