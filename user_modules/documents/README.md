# Documents for OpenLumara

Place the `documents` folder inside `user_modules/`. Open **Settings → Your Modules**, enable **Documents**, and restart OpenLumara so its module installer installs `PyMuPDF` and `python-docx`. Open **Documents** from the paperclip icon in the sidebar near Settings.

The library accepts PDF, Word `.docx`, UTF-8 plain text, Markdown, CSV and TSV files (default limit 32 MiB, configurable under **Settings → Your Modules → Documents → Max file size (MiB)** up to 256 MiB). Attach files in chat or drag-and-drop directly into the Documents modal. Uploaded chat files show clickable badges, and the model receives the document ID, revision, heading outline, and excerpt so it can read, search, or edit immediately.

- **Rich PDF & Word generation**: Markdown headings, `**bold**`, `*italic*`, `` `code` ``, `~~strike~~`, bullet & numbered lists, pipe tables, code blocks, blockquotes, and horizontal rules render cleanly into formatted A4 PDFs and styled `.docx` files.
- **PDF**: page previews with zoom (`50%`–`200%`), arrow-key page navigation, outline jump, exact single-line & all-occurrence replacement, page notes, 90° rotation, append new pages, delete page, and full Markdown rewrite.
- **Word (`.docx`)**: scrollable **Pages** view (bundled `docx-preview` + `JSZip`), **Text** view for click-to-edit paragraphs, automatic paragraph matching across body/tables/headers/footers, `replace`, `replace_all`, `insert_after`, `delete`, `append`, and full Markdown `rewrite`.
- **Markdown / Text / CSV / TSV**: **Preview**/**Raw** toggle for Markdown, **Table**/**Raw** toggle for CSV/TSV, full **Edit source** editor, plus Find & Replace / Insert / Delete / Append.
- **Ask AI & Version history**: click **Ask AI** on any library document to reference it directly in chat. Every edit saves up to 10 prior revisions plus the original in `documents/library.sqlite3`, with one-click **Version history → Restore** and **Rename**.

AI tools: `documents_list`, `documents_read`, `documents_create`, `documents_edit`. AI creations and edits post color-coded chat file cards with preview and **Download**.
