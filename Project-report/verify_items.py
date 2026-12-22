import docx

doc = docx.Document('Project-report/MajorProject_Final_Report_backup.docx')
body = doc._body._element

print("=== FIGURES ===")
fig_list = []
for i, child in enumerate(body):
    tag = child.tag.split('}')[-1]
    if tag == 'p':
        drawings = child.xpath('.//w:drawing | .//w:pict')
        if drawings:
            # find next p with fig
            for j in range(i+1, min(i+5, len(body))):
                if body[j].tag.endswith('p'):
                    pj = docx.text.paragraph.Paragraph(body[j], doc)
                    t = pj.text.strip()
                    if t.lower().startswith('fig.') or t.lower().startswith('figure'):
                        fig_list.append((i, j, t))
                        break

for img_idx, cap_idx, text in fig_list:
    print(f"Img Body[{img_idx:3d}], Cap Body[{cap_idx:3d}]: {text}")

print(f"\nTotal Figures: {len(fig_list)}")

print("\n=== TABLES ===")
tbl_list = []
for i, child in enumerate(body):
    tag = child.tag.split('}')[-1]
    if tag == 'tbl':
        tbl = docx.table.Table(child, doc)
        if len(tbl.rows) > 1 and len(tbl.columns) > 1: # formal table, skip 1-row equation tables
            # find preceding p with Table
            for j in range(i-1, max(0, i-5), -1):
                if body[j].tag.endswith('p'):
                    pj = docx.text.paragraph.Paragraph(body[j], doc)
                    t = pj.text.strip()
                    if t.lower().startswith('table '):
                        tbl_list.append((j, i, t))
                        break

for cap_idx, tbl_idx, text in tbl_list:
    print(f"Cap Body[{cap_idx:3d}], Tbl Body[{tbl_idx:3d}]: {text}")

print(f"\nTotal Tables: {len(tbl_list)}")

