# pantry/export.py (excerpt): the only code that reads lots for export-xml
def export_xml(lots, start, end):
    print('<?xml version="1.0"?><ledgerly-import version="3">')
    ...
# grep of the repo and of Mara's scripts folder (2026-12-01) for "export-xml" and "export_xml": only cli.py:88 and this file.
