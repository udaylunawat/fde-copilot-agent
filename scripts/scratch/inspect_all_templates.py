import requests
from bs4 import BeautifulSoup
import json
import html
import re
import base64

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

with open('/usr/local/google/home/udaylunawat/Desktop/l300/all_activities.json') as f:
    activities = json.load(f)

print(f"Loaded {len(activities)} top-level activities.")

detailed_activities = []

for idx, act in enumerate(activities, 1):
    url = act['full_url']
    print(f"\n[{idx}/{len(activities)}] Checking: {act['title']} ({url})")
    
    r = requests.get(url, cookies=partner_cookies, headers=headers)
    soup = BeautifulSoup(r.text, 'html.parser')
    
    menu = soup.find('ql-contents-menu')
    if menu and menu.get('modules'):
        raw_modules = html.unescape(menu['modules'])
        modules = json.loads(raw_modules)
        print(f"  Found {len(modules)} module sections in menu:")
        sub_items = []
        for m in modules:
            m_title = m.get('title', 'Module')
            for step in m.get('steps', []):
                for sub_act in step.get('activities', []):
                    sub_item = {
                        'parent_title': act['title'],
                        'parent_url': url,
                        'section': act['section'],
                        'module_title': m_title,
                        'sub_id': sub_act.get('id'),
                        'sub_title': sub_act.get('title'),
                        'sub_type': sub_act.get('type'),
                        'sub_href': sub_act.get('href'),
                        'sub_url': f"https://partner.skills.google{sub_act.get('href')}" if sub_act.get('href') else None,
                    }
                    sub_items.append(sub_item)
                    print(f"    - [{sub_act.get('type')}] {sub_act.get('title')} -> {sub_item['sub_url']}")
        act['sub_items'] = sub_items
    else:
        # Check if it is a lab or focus page directly
        print(f"  Direct activity page: {act['title']}")
        act['sub_items'] = [{
            'parent_title': act['title'],
            'parent_url': url,
            'section': act['section'],
            'module_title': act['title'],
            'sub_id': act.get('id'),
            'sub_title': act['title'],
            'sub_type': 'direct_lab' if 'lab' in url or 'course_templates' in url else 'direct_page',
            'sub_href': act.get('href'),
            'sub_url': url
        }]
    detailed_activities.append(act)

with open('/usr/local/google/home/udaylunawat/Desktop/l300/detailed_curriculum.json', 'w') as out:
    json.dump(detailed_activities, out, indent=2)

print(f"\nCurriculum tree saved to detailed_curriculum.json")
