import markdown
from weasyprint import HTML
import re
import os


def merge_table_caption(html):
    pattern = r'<p>Таблица\s+(\d+\.\d+)</p>\s*<p>(.*?)</p>'

    def repl(match):
        number = match.group(1)
        title = match.group(2)

        return f'''
        <figcaption>
            <span class="table-number">Таблица {number}</span>
            <span class="table-title">{title}</span>
        </figcaption>
        '''

    return re.sub(pattern, repl, html, flags=re.DOTALL)


def fix_image_paths(html_text, vault_root):
    """
    Заменяет относительные пути к картинкам на абсолютные.
    Все картинки лежат в vault_root/attachments.
    """
    from urllib.parse import unquote
    
    def replace_path(match):
        img_tag = match.group(0)
        src_match = re.search(r'src="([^"]*)"', img_tag)
        if not src_match:
            return img_tag
        
        src = src_match.group(1)
        
        # Пропускаем data:image, http, file://
        if src.startswith('data:') or src.startswith('http') or src.startswith('file://'):
            return img_tag
        
        filename = unquote(os.path.basename(src))
        abs_path = os.path.join(vault_root, 'attachments', filename)
        
        if os.path.exists(abs_path):
            print(f"✅ {filename}")
            return img_tag.replace(f'src="{src}"', f'src="file://{abs_path}"')
        
        print(f"⚠️ Не найдена: {filename}")
        return img_tag
    
    return re.sub(r'<img[^>]*>', replace_path, html_text)


def fix_markdown_images(md_text):
    """
    Заменяет все ![alt](src) на <figure> с размерами под A4.
    Оставляет alt ПУСТЫМ, подпись будет взята из первого <p> после картинки.
    """
    def replace_md_image(match):
        src = match.group(1)
        return (
            f'<figure>'
            f'<img src="{src}" alt="" '
            f'style="max-width: 170mm; max-height: 200mm; '
            f'width: auto; height: auto; display: block; margin: 0 auto;">'
            f'</figure>'
        )
    
    # Шаблон для ![любой текст](путь)
    return re.sub(r'!\[[^\]]*\]\(([^)]+)\)', replace_md_image, md_text)


def move_caption_to_figure(html_text):
    """
    Ищет <figure>...</figure> и следующий за ним <p>текст</p>.
    Переносит текст параграфа внутрь <figcaption>.
    Работает даже если между ними пустые строки.
    """
    # Шаблон: </figure> + ЛЮБЫЕ пробелы/переносы + <p>ТЕКСТ</p>
    pattern = r'(</figure>)\s*<p>(.*?)</p>'
    
    def replacer(match):
        figure_end = match.group(1)
        caption_text = match.group(2)
        return f'<figcaption>{caption_text}</figcaption>{figure_end}'
    
    # Применяем один раз для каждой картинки (жадность не нужна)
    return re.sub(pattern, replacer, html_text, count=0, flags=re.DOTALL)


def convert_markdown_to_pdf(md_file_path, css_file_path, output_pdf_path, html_path=None):
    """
    Конвертирует Markdown-файл в PDF по шаблону ВКР.
    """
    
    # 1. Читаем Markdown
    with open(md_file_path, "r", encoding="utf-8") as f:
        md_text = f.read()

    md_text = fix_markdown_images(md_text)
    
    # 2. Превращаем Markdown в HTML
    html_body = markdown.markdown(
        md_text,
        extensions=[
            'tables',
            'fenced_code',
            'footnotes',
            'toc',
            'attr_list',
        ]
    )

    # 3: переносим <p> после <figure> внутрь <figcaption>
    html_body = move_caption_to_figure(html_body)

    html_body = merge_table_caption(html_body)

    vault_root = "/Users/maksimzinovev/Library/Mobile Documents/iCloud~md~obsidian/Documents/second-brain-vault"

    html_body = fix_image_paths(html_body, vault_root)
    
    # 4. Читаем CSS как строку и вставляем прямо в HTML (СПОСОБ 1)
    #    Или используем абсолютный путь (СПОСОБ 2)
    
    # ----- СПОСОБ 1: Встроить CSS прямо в HTML -----
    with open(css_file_path, "r", encoding="utf-8") as f:
        css_content = f.read()
    
    full_html = f"""
    <!DOCTYPE html>
    <html lang="ru">
    <head>
        <meta charset="UTF-8">
        <style>
            {css_content}
        </style>
    </head>
    <body>
        {html_body}
    </body>
    </html>
    """
    
    # ----- СПОСОБ 2 (альтернативный): абсолютный путь к CSS -----
    # css_absolute_path = os.path.abspath(css_file_path)
    # full_html = f"""
    # <!DOCTYPE html>
    # <html lang="ru">
    # <head>
    #     <meta charset="UTF-8">
    #     <link rel="stylesheet" href="file://{css_absolute_path}">
    # </head>
    # <body>
    #     {html_body}
    # </body>
    # </html>
    # """
    
    # 4. Конвертируем в PDF через WeasyPrint
    HTML(string=full_html).write_pdf(output_pdf_path)
    
    # 5. Сохраняем HTML для проверки (опционально)
    if html_path:
        with open(html_path, 'w', encoding='utf-8') as f:
            f.write(full_html)
    
    print(f"✅ PDF создан: {output_pdf_path}")
    if html_path:
        print(f"✅ HTML сохранён: {html_path}")


convert_markdown_to_pdf(
    md_file_path="/Users/maksimzinovev/Library/Mobile Documents/iCloud~md~obsidian/Documents/second-brain-vault/Политех/Диплом/НИР 7.md",
    css_file_path="style.css",
    output_pdf_path="output.pdf",
    html_path="output.html"
)

# convert_markdown_to_pdf(
#     md_file_path="/Users/maksimzinovev/Library/Mobile Documents/iCloud~md~obsidian/Documents/second-brain-vault/Политех/Диплом/Рефераты.md",
#     css_file_path="style.css",
#     output_pdf_path="abstracts.pdf",
#     html_path="abstracts.html"
# )

from pypdf import PdfWriter

merger = PdfWriter()

with (
    open("title page research 7.pdf", "rb") as input1,
    open("output.pdf", "rb") as input2
):

    merger.append(input1)
    merger.append(input2)

    merger.write("output.pdf")

    print('должно быть склеено')