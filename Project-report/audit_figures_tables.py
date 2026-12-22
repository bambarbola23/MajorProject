import docx

doc = docx.Document('Project-report/MajorProject_Final_Report_backup.docx')
body = doc._body._element

print("=== AUDITING FIGURES ===")
for i, child in enumerate(body):
    tag = child.tag.split('}')[-1]
    if tag == 'p':
        p = docx.text.paragraph.Paragraph(child, doc)
        drawings = child.xpath('.//w:drawing | .//w:pict')
        if drawings:
            # check next paragraph for caption
            next_p_text = ""
            if i + 1 < len(body) and body[i+1].tag.endswith('p'):
                next_p = docx.text.paragraph.Paragraph(body[i+1], doc)
                next_p_text = next_p.text.strip()
            print(f"Fig Image at Body[{i}] -> Caption at Body[{i+1}]: {next_p_text}")

print("\n=== AUDITING TABLES ===")
table_count = 0
for i, child in enumerate(body):
    tag = child.tag.split('}')[-1]
    if tag == 'tbl':
        tbl = docx.table.Table(child, doc)
        r0 = ' | '.join(c.text.strip().replace('\n', ' ') for c in tbl.rows[0].cells)
        prev_p_text = ""
        if i > 0 and body[i-1].tag.endswith('p'):
            prev_p = docx.text.paragraph.Paragraph(body[i-1], doc)
            prev_p_text = prev_p.text.strip()
        print(f"Table at Body[{i}] (rows={len(tbl.rows)}, cols={len(tbl.columns)}) -> Caption at Body[{i-1}]: {prev_p_text}")
        table_count += 1

