import os, json, html, requests, re
from bs4 import BeautifulSoup

partner_cookies = {}
with open('/usr/local/google/home/udaylunawat/Desktop/l300/cookies.txt') as f:
    for line in f:
        line = line.strip()
        if line and not line.startswith('#'):
            p = line.split('\t')
            if len(p) >= 7 and 'skills.google' in p[0]:
                partner_cookies[p[5].strip()] = p[6].strip()

headers = {'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/151.0.0.0 Safari/537.36'}
session = requests.Session()
session.cookies.update(partner_cookies)
session.headers.update(headers)

def html_to_md_simple(html_str):
    if not html_str:
        return ''
    soup = BeautifulSoup(str(html_str), 'html.parser')
    return soup.get_text().strip()

md_root = '/usr/local/google/home/udaylunawat/Desktop/l300/L300_Course_Markdown'

updated_quizzes = 0
for root, dirs, files in os.walk(md_root):
    for f in files:
        if f.startswith('Quiz_') and f.endswith('.md'):
            file_path = os.path.join(root, f)
            with open(file_path, 'r', encoding='utf-8') as qf:
                content = qf.read()
                
            m_src = re.search(r'\*\*Source:\*\*\s*(https://partner.skills.google[^\s\n]+)', content)
            if not m_src:
                continue
            quiz_url = m_src.group(1)
            
            try:
                r = session.get(quiz_url, timeout=15)
                soup = BeautifulSoup(r.text, 'html.parser')
                quiz_tag = soup.find('ql-quiz')
                if not quiz_tag or not quiz_tag.get('quizversion'):
                    continue
                    
                quiz_data = json.loads(html.unescape(quiz_tag['quizversion']))
                resp_data = {}
                if quiz_tag.get('quizresponse'):
                    resp_data = json.loads(html.unescape(quiz_tag['quizresponse']))
                    
                items = quiz_data.get('quizItems', [])
                user_responses = {str(ir.get('quizItemId')): ir for ir in resp_data.get('itemResponses', [])}
                
                title_line = content.splitlines()[0]
                course_line = [l for l in content.splitlines() if l.startswith('**Course:**')][0]
                
                md_lines = [
                    title_line,
                    f'\n{course_line}',
                    f'**Source:** {quiz_url}',
                    f'**Total Questions:** {len(items)}\n',
                    '---\n'
                ]
                
                for q_idx, q in enumerate(items, 1):
                    q_id = str(q.get('id'))
                    stem = q.get('stem', '')
                    options = q.get('options', q.get('choiceItems', []))
                    global_explanation = q.get('explanation', '')
                    user_res = user_responses.get(q_id, {})
                    selected_choice = str(user_res.get('choiceId', ''))
                    
                    md_lines.append(f'### Question {q_idx}')
                    md_lines.append(f'**{html_to_md_simple(stem)}**\n')
                    
                    for opt in options:
                        opt_id = str(opt.get('id'))
                        opt_text = html_to_md_simple(opt.get('title') or opt.get('text') or '')
                        is_correct = opt.get('isAnswer', False) or opt.get('isCorrect', False)
                        rationale = opt.get('rationale') or ''
                        
                        check = '[ ]'
                        label = ''
                        if is_correct:
                            check = '[x]'
                            label = ' *(Correct Answer)*'
                        elif opt_id == selected_choice:
                            check = '[x]'
                            label = ' *(Selected)*'
                            
                        md_lines.append(f'* {check} {opt_text}{label}')
                        if rationale:
                            md_lines.append(f'  > {html_to_md_simple(rationale)}')
                        
                    if global_explanation:
                        md_lines.append(f'\n**Explanation:**\n{html_to_md_simple(global_explanation)}')
                    md_lines.append('\n---\n')
                    
                with open(file_path, 'w', encoding='utf-8') as out_f:
                    out_f.write('\n'.join(md_lines))
                print(f'Updated: {f} ({len(items)} questions with full options & explanations)')
                updated_quizzes += 1
            except Exception as e:
                print(f'Error updating {f}: {e}')

print(f'\n🎉 Successfully updated {updated_quizzes} Quiz documents with complete choice items, answers, and rationales!')
