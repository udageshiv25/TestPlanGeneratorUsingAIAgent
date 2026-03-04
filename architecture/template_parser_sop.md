# PDF Template Parser SOP
**Layer:** Architecture (Layer 1)  
**Purpose:** Extract text structure from PDF test plan templates  
**Owner:** Backend Service  
**Last Updated:** 2026-03-04

---

## 🎯 Goal

Parse uploaded PDF template files to extract text content, identify section structure, and store in normalized format for LLM context building.

---

## 📥 Inputs

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `pdfFile` | binary | Yes | PDF file upload (multipart/form-data) |
| `filename` | string | Yes | Original filename |

**Constraints:**
- File size: <5MB
- Format: PDF (.pdf extension)
- MIME type: application/pdf

---

## 📤 Outputs

```json
{
  "templateId": "uuid-v4",
  "filename": "testplan_template.pdf",
  "uploadedAt": "2026-03-04T15:00:00Z",
  "extractedText": "Full text content...",
  "sections": [
    {
      "title": "Test Objectives",
      "content": "Define the goals...",
      "level": 1,
      "order": 1
    },
    {
      "title": "Test Scope",
      "content": "In scope: ...",
      "level": 1,
      "order": 2
    },
    {
      "title": "Functional Tests",
      "content": "",
      "level": 2,
      "order": 3
    }
  ],
  "metadata": {
    "pageCount": 5,
    "fileSize": 245678,
    "parsedAt": "2026-03-04T15:00:05Z",
    "parseMethod": "pdfplumber"
  },
  "isActive": true
}
```

---

## 🔧 Tool Logic

### 1. File Validation

```python
def validate_pdf(file, filename):
    # Check extension
    if not filename.lower().endswith('.pdf'):
        return error("File must be PDF format")
    
    # Check size
    file.seek(0, 2)  # End of file
    size = file.tell()
    file.seek(0)  # Reset
    if size > 5 * 1024 * 1024:  # 5MB
        return error(f"File too large: {size} bytes (max 5MB)")
    
    # Check MIME type
    magic_bytes = file.read(4)
    file.seek(0)
    if magic_bytes != b'%PDF':
        return error("Invalid PDF file (missing PDF header)")
    
    return valid()
```

### 2. Text Extraction

**Primary Method: pdfplumber**
```python
import pdfplumber

def extract_text_pdfplumber(pdf_path):
    text = ""
    with pdfplumber.open(pdf_path) as pdf:
        for page in pdf.pages:
            text += page.extract_text() or ""
            text += "\n\n"  # Page separator
    return text.strip()
```

**Fallback Method: PyPDF2**
```python
from PyPDF2 import PdfReader

def extract_text_pypdf2(pdf_path):
    reader = PdfReader(pdf_path)
    text = ""
    for page in reader.pages:
        text += page.extract_text() or ""
        text += "\n\n"
    return text.strip()
```

### 3. Section Identification

**Pattern Matching:**
- **Level 1 Headers:** Lines in ALL CAPS, or numbered (1., 2., 3.)
- **Level 2 Headers:** Lines starting with number+letter (1.1, 1.2) or bold formatting
- **Content:** Text between headers

**Algorithm:**
```python
def parse_sections(text):
    sections = []
    lines = text.split('\n')
    current_section = None
    order = 0
    
    for line in lines:
        line = line.strip()
        if not line:
            continue
        
        # Level 1: All caps or numbered
        if line.isupper() or re.match(r'^\d+\.\s+', line):
            if current_section:
                sections.append(current_section)
            order += 1
            current_section = {
                'title': line,
                'content': '',
                'level': 1,
                'order': order
            }
        # Level 2: Subsection
        elif re.match(r'^\d+\.\d+', line):
            if current_section:
                sections.append(current_section)
            order += 1
            current_section = {
                'title': line,
                'content': '',
                'level': 2,
                'order': order
            }
        # Content line
        else:
            if current_section:
                current_section['content'] += line + '\n'
    
    if current_section:
        sections.append(current_section)
    
    return sections
```

### 4. Storage

- Save PDF file to `templates/{templateId}.pdf`
- Store metadata in database `templates` table
- Set `isActive=true` (deactivate previous templates)
- Return template object

---

## ⚠️ Edge Cases

1. **Scanned PDF (Image-based):**
   - Text extraction returns empty
   - **Action:** Return error "Template is image-based, requires OCR"
   - **Future:** Integrate Azure Form Recognizer for OCR

2. **Encrypted/Password-protected:**
   - pypdf2 throws exception
   - **Action:** Return error "PDF is encrypted, upload unprotected version"

3. **No Clear Structure:**
   - No headers detected
   - **Action:** Store full text as single section, warn user

4. **Mixed Languages:**
   - Preserve as-is, non-English text acceptable
  
5. **Tables/Charts:**
   - pdfplumber extracts table text row-by-row
   - Format may be messy, acceptable for context

6. **Very Long Template:**
   - >20 pages may contain too much detail
   - **Action:** Warn user, but allow (LLM will truncate if needed)

---

## 🔒 Security Notes

- **Validate upload:** Check magic bytes, not just extension
- **Scan for malware:** (Future: integrate antivirus API)
- **Sanitize filename:** Remove path traversal characters (`../`)
- **Store separately:** Templates dir outside web root
- **Access control:** Only authenticated users can upload

---

## 📊 Performance

- **Parse time:** <2 seconds for typical 5-page PDF
- **Storage:** ~200KB per template (text + metadata)
- **Concurrent uploads:** Queue processing (max 3 simultaneous)

---

## 🧪 Test Cases

1. **Valid template:** Upload 5-page structured PDF, verify sections extracted
2. **Large file:** Upload 6MB PDF, verify rejection
3. **Non-PDF:** Upload .docx file renamed to .pdf, verify rejection
4. **Empty PDF:** Upload blank PDF, verify graceful handling
5. **Scanned PDF:** Upload image-based PDF, verify error message
6. **Special chars:** Filename with Unicode, verify sanitization
7. **Encrypted PDF:** Upload password-protected, verify error

---

## 📝 Maintenance Notes

**Libraries:**
- `pdfplumber==0.10.3` - Primary parser (better table handling)
- `pypdf2==3.0.1` - Fallback parser

**Known Issues:**
- Some PDFs with complex layouts extract text out of order
- Headers in footers may be misidentified
- Non-standard fonts may not extract cleanly

**Workarounds:**
- Manual section editing in UI (future feature)
- Allow users to provide section structure separately

**Future Enhancements:**
- OCR support for scanned PDFs (Azure Form Recognizer)
- Table extraction and preservation
- Formula/equation handling
- Multi-column layout support

**Last Update:** 2026-03-04  
**Next Review:** 2026-06-01
