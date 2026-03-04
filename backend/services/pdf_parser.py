"""
PDF Template Parser Service
Implements template_parser_sop.md specifications
"""

import pdfplumber
import PyPDF2
import re
import os
import uuid
from typing import Dict, Any, List, Optional
from pathlib import Path
import logging

logger = logging.getLogger(__name__)


class PDFParser:
    """Parser for PDF template files"""
    
    MAX_FILE_SIZE = 5 * 1024 * 1024  # 5MB
    ALLOWED_EXTENSION = '.pdf'
    PDF_MAGIC_BYTES = b'%PDF'
    
    def __init__(self, storage_dir: str = './data/templates'):
        """
        Initialize PDF parser
        
        Args:
            storage_dir: Directory to store uploaded templates
        """
        self.storage_dir = Path(storage_dir)
        self.storage_dir.mkdir(parents=True, exist_ok=True)
    
    def validate_file(self, file_path: str) -> Dict[str, Any]:
        """
        Validate PDF file per SOP
        
        Checks:
        - File extension is .pdf
        - File size < 5MB
        - Magic bytes are %PDF (not just extension spoofing)
        
        Args:
            file_path: Path to PDF file
            
        Returns:
            Validation result
        """
        issues = []
        
        # Check existence
        if not os.path.exists(file_path):
            return {
                'is_valid': False,
                'issues': ['File does not exist']
            }
        
        # Check extension
        if not file_path.lower().endswith(self.ALLOWED_EXTENSION):
            issues.append(f'Invalid file extension. Only {self.ALLOWED_EXTENSION} allowed')
        
        # Check size
        file_size = os.path.getsize(file_path)
        if file_size > self.MAX_FILE_SIZE:
            size_mb = file_size / (1024 * 1024)
            issues.append(f'File too large ({size_mb:.2f}MB). Maximum {self.MAX_FILE_SIZE / (1024 * 1024)}MB')
        
        # Check magic bytes
        try:
            with open(file_path, 'rb') as f:
                magic = f.read(4)
                if not magic.startswith(self.PDF_MAGIC_BYTES):
                    issues.append('Invalid PDF file (magic bytes check failed)')
        except Exception as e:
            issues.append(f'Cannot read file: {str(e)}')
        
        return {
            'is_valid': len(issues) == 0,
            'issues': issues,
            'file_size': file_size
        }
    
    def parse_template(self, file_path: str, filename: str) -> Dict[str, Any]:
        """
        Parse PDF template and extract structure
        
        Per SOP: Uses pdfplumber (primary) with PyPDF2 fallback
        Identifies sections by heading patterns
        
        Args:
            file_path: Path to PDF file
            filename: Original filename
            
        Returns:
            Parsed template data
            
        Raises:
            ValueError: Invalid file format or parsing error
        """
        # Validate file
        validation = self.validate_file(file_path)
        if not validation['is_valid']:
            raise ValueError(f"Invalid PDF file: {', '.join(validation['issues'])}")
        
        # Extract text
        try:
            extracted_text = self._extract_text_pdfplumber(file_path)
        except Exception as e:
            logger.warning(f"pdfplumber failed, trying PyPDF2 fallback: {str(e)}")
            try:
                extracted_text = self._extract_text_pypdf2(file_path)
            except Exception as e2:
                raise ValueError(f"PDF text extraction failed: {str(e2)}")
        
        # Check if scanned/encrypted
        if not extracted_text or len(extracted_text.strip()) < 10:
            raise ValueError(
                "Cannot extract text from PDF. "
                "File may be scanned (requires OCR), encrypted, or corrupted."
            )
        
        # Identify sections
        sections = self._identify_sections(extracted_text)
        
        if not sections:
            # No structure detected - treat as single section
            logger.warning("No section structure detected. Creating single section.")
            sections = [{
                'level': 1,
                'heading': 'Test Plan',
                'content': extracted_text
            }]
        
        # Generate unique ID and save
        template_id = str(uuid.uuid4())
        stored_path = self._store_file(file_path, template_id, filename)
        
        return {
            'id': template_id,
            'filename': filename,
            'file_path': str(stored_path),
            'extracted_text': extracted_text,
            'sections': sections,
            'metadata': {
                'section_count': len(sections),
                'character_count': len(extracted_text),
                'file_size': validation['file_size']
            }
        }
    
    def _extract_text_pdfplumber(self, file_path: str) -> str:
        """
        Extract text using pdfplumber (primary method)
        
        Handles tables and preserves layout better
        """
        text_parts = []
        
        with pdfplumber.open(file_path) as pdf:
            for page in pdf.pages:
                # Extract text
                page_text = page.extract_text()
                if page_text:
                    text_parts.append(page_text)
                
                # Extract tables separately
                tables = page.extract_tables()
                for table in tables:
                    # Convert table to text representation
                    table_text = '\n'.join([' | '.join([str(cell) for cell in row]) for row in table])
                    text_parts.append(table_text)
        
        return '\n\n'.join(text_parts)
    
    def _extract_text_pypdf2(self, file_path: str) -> str:
        """
        Extract text using PyPDF2 (fallback method)
        
        Simpler extraction, may lose some formatting
        """
        text_parts = []
        
        with open(file_path, 'rb') as file:
            pdf_reader = PyPDF2.PdfReader(file)
            
            # Check if encrypted
            if pdf_reader.is_encrypted:
                raise ValueError("PDF is encrypted. Please provide an unencrypted version.")
            
            for page in pdf_reader.pages:
                text = page.extract_text()
                if text:
                    text_parts.append(text)
        
        return '\n\n'.join(text_parts)
    
    def _identify_sections(self, text: str) -> List[Dict[str, Any]]:
        """
        Identify sections in extracted text per SOP
        
        Patterns:
        - ALL CAPS text = Level 1 heading
        - Numbered (1., 1.1) = Heading
        - Detection threshold: standalone line, <100 chars, not part of paragraph
        
        Returns:
            List of sections with level, heading, content
        """
        sections = []
        lines = text.split('\n')
        
        current_section = None
        
        for i, line in enumerate(lines):
            stripped = line.strip()
            if not stripped:
                continue
            
            # Pattern 1: ALL CAPS heading (Level 1)
            if self._is_all_caps_heading(stripped):
                if current_section:
                    sections.append(current_section)
                current_section = {
                    'level': 1,
                    'heading': stripped.title(),  # Convert to title case
                    'content': ''
                }
                continue
            
            # Pattern 2: Numbered heading (1. or 1.1)
            numbered_match = re.match(r'^(\d+)\.(\d+)?\s+(.+)$', stripped)
            if numbered_match and len(stripped) < 100:
                if current_section:
                    sections.append(current_section)
                
                # Level based on numbering depth
                level = 1 if not numbered_match.group(2) else 2
                heading = numbered_match.group(3).strip()
                
                current_section = {
                    'level': level,
                    'heading': heading,
                    'content': ''
                }
                continue
            
            # Pattern 3: Title Case heading (first char uppercase, <80 chars, looks like title)
            if self._is_title_heading(stripped, i, lines):
                if current_section:
                    sections.append(current_section)
                current_section = {
                    'level': 2,
                    'heading': stripped,
                    'content': ''
                }
                continue
            
            # Content line
            if current_section:
                current_section['content'] += line + '\n'
        
        # Add last section
        if current_section:
            sections.append(current_section)
        
        return sections
    
    def _is_all_caps_heading(self, text: str) -> bool:
        """Check if text is ALL CAPS heading"""
        # Remove spaces and special chars for check
        alpha_only = ''.join(c for c in text if c.isalpha())
        if not alpha_only:
            return False
        
        # Must be short (<100 chars) and all uppercase
        return len(text) < 100 and alpha_only.isupper() and len(alpha_only) > 2
    
    def _is_title_heading(self, text: str, line_index: int, all_lines: List[str]) -> bool:
        """
        Check if text is a Title Case heading
        
        Heuristics:
        - Starts with capital letter
        - < 80 characters
        - Not followed immediately by another sentence
        - Doesn't end with period
        """
        if len(text) > 80:
            return False
        
        if not text[0].isupper():
            return False
        
        if text.endswith('.') or text.endswith(','):
            return False
        
        # Check next line (if exists) - should be blank or start of paragraph
        if line_index + 1 < len(all_lines):
            next_line = all_lines[line_index + 1].strip()
            # If next line is another title-like thing, this is probably a heading
            if not next_line or len(next_line) < 80:
                return True
        
        return False
    
    def _store_file(self, source_path: str, template_id: str, original_filename: str) -> Path:
        """
        Store uploaded file in templates directory
        
        Args:
            source_path: Source file path
            template_id: UUID for the template
            original_filename: Original filename
            
        Returns:
            Stored file path
        """
        # Sanitize filename (keep extension only)
        extension = Path(original_filename).suffix
        safe_filename = f"{template_id}{extension}"
        destination = self.storage_dir / safe_filename
        
        # Copy file
        import shutil
        shutil.copy2(source_path, destination)
        
        logger.info(f"Stored template: {destination}")
        return destination
    
    def delete_template(self, file_path: str) -> bool:
        """
        Delete stored template file
        
        Args:
            file_path: Path to template file
            
        Returns:
            True if deleted, False otherwise
        """
        try:
            Path(file_path).unlink(missing_ok=True)
            logger.info(f"Deleted template: {file_path}")
            return True
        except Exception as e:
            logger.error(f"Failed to delete template {file_path}: {str(e)}")
            return False
