import zipfile, re
z = zipfile.ZipFile(r'C:\Users\123\Downloads\Telegram Desktop\Экзаменационные_вопросы_1_курс_1_семестр.docx')
xml = z.read('word/document.xml')
s = xml.decode('utf-8')
texts = re.findall(r'<w:t[^>]*>(.*?)</w:t>', s, re.S)
with open('extracted_utf8.txt', 'w', encoding='utf-8') as f:
    for i, t in enumerate(texts):
        f.write(f'{i}: {t}\n')
print('written', len(texts), 'texts')
# Show char codes for first text
t = texts[4]
print('First text char codes:', [ord(c) for c in t[:30]])
print('First text:', t)
