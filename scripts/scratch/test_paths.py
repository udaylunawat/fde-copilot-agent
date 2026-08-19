import os
import requests
from bs4 import BeautifulSoup

partner_cookies = {}
with open('/usr/local/google/home/udaylunawat/Desktop/l300/cookies.txt', 'r', encoding='utf-8') as f:
    for line in f:
        line = line.strip()
        if not line or line.startswith('#'):
            continue
        parts = line.split('\t')
        if len(parts) >= 7 and 'skills.google' in parts[0]:
            partner_cookies[parts[5]] = parts[6]

print(f"Loaded {len(partner_cookies)} partner cookies")

headers = {
    'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/151.0.0.0 Safari/537.36'
}

test_paths = [
    ('Learning Path 1 (3476)', 'https://partner.skills.google/paths/3476'),
    ('Challenge Lab 1 (1568)', 'https://partner.skills.google/course_templates/1568'),
    ('Learning Path 2 (4144)', 'https://partner.skills.google/paths/4144'),
    ('Challenge Lab 2 (1435)', 'https://partner.skills.google/course_templates/1435'),
    ('Learning Path 3 (4306)', 'https://partner.skills.google/paths/4306'),
    ('Challenge Lab 3 (1754)', 'https://partner.skills.google/course_templates/1754'),
    ('Learning Path 4 (3575)', 'https://partner.skills.google/paths/3575'),
    ('Challenge Lab 4 (1665)', 'https://partner.skills.google/paths/3575/course_templates/1665'),
    ('Learning Path 5 (3581)', 'https://partner.skills.google/paths/3581'),
    ('Challenge Lab 5 (1632)', 'https://partner.skills.google/paths/3581/course_templates/1632'),
    ('Learning Path 6 (3810)', 'https://partner.skills.google/paths/3810'),
    ('Challenge Lab 6 (1749)', 'https://partner.skills.google/course_templates/1749'),
]

for label, url in test_paths:
    r = requests.get(url, cookies=partner_cookies, headers=headers)
    soup = BeautifulSoup(r.text, 'html.parser')
    h1 = soup.find('h1').get_text(strip=True) if soup.find('h1') else 'No H1'
    print(f"{label} -> Status: {r.status_code}, FinalURL: {r.url}, H1: {h1}")
