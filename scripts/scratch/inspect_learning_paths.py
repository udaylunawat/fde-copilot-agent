import requests
from bs4 import BeautifulSoup
import json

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

url = 'https://partner.skills.google/paths/3476'
r = requests.get(url, cookies=partner_cookies, headers=headers)
soup = BeautifulSoup(r.text, 'html.parser')

print("Page title:", soup.title.string if soup.title else "")
print("H1:", soup.find('h1').get_text(strip=True) if soup.find('h1') else "")

# Find all course links / modules in path
links = []
for a in soup.find_all('a', href=True):
    href = a['href']
    if any(k in href for k in ['/course_templates/', '/courses/', '/paths/', '/activities/', '/modules/']):
        links.append((href, a.get_text(strip=True)))

print(f"Found {len(links)} course/module links in path 3476:")
for h, t in links:
    print(f"  {t} -> {h}")

with open('/usr/local/google/home/udaylunawat/Desktop/l300/path_3476.html', 'w') as f:
    f.write(r.text)

