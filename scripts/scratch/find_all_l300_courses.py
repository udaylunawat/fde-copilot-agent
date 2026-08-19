import requests
from bs4 import BeautifulSoup
import json
import html

partner_cookies = {}
with open('/usr/local/google/home/udaylunawat/Desktop/l300/cookies.txt', 'r', encoding='utf-8') as f:
    for line in f:
        line = line.strip()
        if not line or line.startswith('#'):
            continue
        parts = line.split('\t')
        if len(parts) >= 7 and 'skills.google' in parts[0]:
            partner_cookies[parts[5]] = parts[6]

headers = {
    'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/151.0.0.0 Safari/537.36'
}

paths = [
    ("Section 1 - Module 1: Accelerate Development with Antigravity", "https://partner.skills.google/paths/3476"),
    ("Section 1 - Module 2: Deploy an Agent with Agent Development Kit (ADK)", "https://partner.skills.google/paths/4144"),
    ("Section 1 - Module 3: Deploy Evaluate and Improve Agent Development Kit Agents", "https://partner.skills.google/paths/4306"),
    ("Section 2 - Module 4: Deploy Gemini Enterprise with Workspace Data & Model Armor", "https://partner.skills.google/paths/3575"),
    ("Section 2 - Module 5: Add Agents to Gemini Enterprise", "https://partner.skills.google/paths/3581"),
    ("Section 2 - Module 6: Govern Agent Access with Gemini Enterprise Agent Platform", "https://partner.skills.google/paths/3810"),
]

all_activities = []

for section_name, path_url in paths:
    print(f"\n========================================================")
    print(f"FETCHING: {section_name} ({path_url})")
    print(f"========================================================")
    
    r = requests.get(path_url, cookies=partner_cookies, headers=headers)
    soup = BeautifulSoup(r.text, 'html.parser')
    
    # Extract from ql-contents-menu or ql-activity-card
    menu = soup.find('ql-contents-menu')
    if menu and menu.get('modules'):
        raw_modules = html.unescape(menu['modules'])
        modules_data = json.loads(raw_modules)
        for m in modules_data:
            for step in m.get('steps', []):
                for act in step.get('activities', []):
                    act_item = {
                        'section': section_name,
                        'path_url': path_url,
                        'id': act.get('id'),
                        'title': act.get('title'),
                        'href': act.get('href'),
                        'full_url': f"https://partner.skills.google{act.get('href')}",
                        'description': act.get('description'),
                        'duration': act.get('duration')
                    }
                    all_activities.append(act_item)
                    print(f"  * [{act.get('title')}] -> https://partner.skills.google{act.get('href')}")
    else:
        # Fallback to ql-activity-card
        cards = soup.find_all('ql-activity-card')
        for c in cards:
            path = c.get('path')
            name = c.get('name')
            act_item = {
                'section': section_name,
                'path_url': path_url,
                'id': None,
                'title': name,
                'href': path,
                'full_url': f"https://partner.skills.google{path}",
                'description': c.get('description'),
                'duration': c.get('duration')
            }
            all_activities.append(act_item)
            print(f"  * [{name}] -> https://partner.skills.google{path}")

print(f"\n\nTotal courses/activities found across all 6 paths: {len(all_activities)}")
with open('/usr/local/google/home/udaylunawat/Desktop/l300/all_activities.json', 'w') as out:
    json.dump(all_activities, out, indent=2)

