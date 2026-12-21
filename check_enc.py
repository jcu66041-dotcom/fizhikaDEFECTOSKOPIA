import zipfile, re
z = zipfile.ZipFile(r'C:\Users\123\Downloads\Telegram Desktop\Экзаменационные_вопросы_1_курс_1_семестр.docx')
xml = z.read('word/document.xml')
print(xml[:400])
print('---')
m = re.search(rb'encoding=[\"\']([^\"\']+)', xml)
print('declared encoding:', m.group(1) if m else None)

# Try various decodings
for enc in ['utf-8', 'cp1251', 'cp1252', 'cp866', 'koi8-r', 'iso-8859-5', 'mac-cyrillic']:
    try:
        s = xml.decode(enc)
        print(f'{enc}: OK, first 150 chars: {s[:150]!r}')
    except Exception as e:
        print(f'{enc}: FAIL {e}')
