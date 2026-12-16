# Sources

| File | URL | Downloaded | Size (bytes) | Pages |
|---|---|---|---|---|
| labour_law.pdf | https://www.mohre.gov.ae/assets/download/3bde4984/Federal%20Decree-Law%20No.%2033%20of%202021%20Regarding%20the%20Regulation%20of%20Employment%20Relationship%20and%20its%20amendments_638990571068264034.pdf.aspx | 2026-12-16 | 1077287 | 38 PDF pages (two-page spreads) |

## What the PDF contains

The MOHRE file holds BOTH documents, so no separate Executive Regulations download is needed:

- PDF pages 1-23: Federal Decree-Law No. (33) of 2021 Regarding the Regulation of Employment Relationships, consolidated with its amendments (Federal Decree-Law No. 14 of 2022 for Article 8; Federal Decree-Law No. 9 of 2024 for Articles 54 and 60). `parse_docs.py` tags these articles `"source": "Law"` (pages 4-23 hold the articles).
- PDF pages 24-38: Cabinet Resolution No. (1) of 2022 On the Implementation of Federal Decree-Law No. (33) of 2021 (the Executive Regulations). Tagged `"source": "Reg"` (pages 26-38 hold the articles).

Official standalone source for the Regulations, if ever needed: https://uaelegislation.gov.ae/en/legislations/1547/download

## Parsing notes

- Regulations Article (2) "Classification of Establishments" has no "Article (2)" heading in the PDF; it is numbered from its position.
- Amendment footnotes and asterisk markers are dropped; the consolidated (amended) wording is kept.
