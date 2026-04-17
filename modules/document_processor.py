"""
Advanced Document Processing Module
Provides OCR, PDF analysis, document classification, and entity extraction
"""
import os
import re
import pandas as pd
import numpy as np
from typing import Dict, List, Optional, Tuple, Any, Union
from dataclasses import dataclass
from pathlib import Path
from datetime import datetime
import io
import base64


@dataclass
class DocumentInfo:
    """Document metadata and analysis results."""
    filename: str
    file_type: str
    file_size: int
    page_count: int
    text_content: str
    extracted_tables: List[pd.DataFrame]
    entities: Dict[str, List[str]]
    classification: str
    confidence: float
    language: str
    processing_time: float


class OCRProcessor:
    """Optical Character Recognition for images and PDFs."""
    
    def __init__(self):
        self.tesseract_available = self._check_tesseract()
        self.paddle_available = self._check_paddle()
    
    def _check_tesseract(self) -> bool:
        """Check if Tesseract OCR is available."""
        try:
            import pytesseract
            pytesseract.get_tesseract_version()
            return True
        except:
            return False
    
    def _check_paddle(self) -> bool:
        """Check if PaddleOCR is available."""
        try:
            from paddleocr import PaddleOCR
            return True
        except:
            return False
    
    def extract_text_from_image(self, image_path: str, 
                                 language: str = 'eng') -> str:
        """
        Extract text from image using OCR.
        
        Args:
            image_path: Path to image file
            language: OCR language code
            
        Returns:
            Extracted text
        """
        if self.paddle_available:
            return self._extract_with_paddle(image_path, language)
        elif self.tesseract_available:
            return self._extract_with_tesseract(image_path, language)
        else:
            raise ImportError("No OCR engine available. Install pytesseract or paddleocr")
    
    def _extract_with_tesseract(self, image_path: str, language: str) -> str:
        """Extract text using Tesseract OCR."""
        import pytesseract
        from PIL import Image
        
        image = Image.open(image_path)
        text = pytesseract.image_to_string(image, lang=language)
        return text.strip()
    
    def _extract_with_paddle(self, image_path: str, language: str) -> str:
        """Extract text using PaddleOCR."""
        from paddleocr import PaddleOCR
        
        ocr = PaddleOCR(use_angle_cls=True, lang=language[:2] if language != 'eng' else 'en')
        result = ocr.ocr(image_path, cls=True)
        
        texts = []
        for line in result:
            for word_info in line:
                texts.append(word_info[1][0])
        
        return '\n'.join(texts)
    
    def extract_text_from_pdf_images(self, pdf_path: str) -> List[str]:
        """
        Convert PDF pages to images and extract text.
        
        Returns:
            List of extracted text per page
        """
        from pdf2image import convert_from_path
        
        images = convert_from_path(pdf_path, dpi=200)
        texts = []
        
        for i, image in enumerate(images):
            # Save temporarily
            temp_path = f"/tmp/pdf_page_{i}.png"
            image.save(temp_path, 'PNG')
            
            # Extract text
            text = self.extract_text_from_image(temp_path)
            texts.append(text)
            
            # Clean up
            os.remove(temp_path)
        
        return texts


class PDFAnalyzer:
    """Advanced PDF document analysis."""
    
    def __init__(self):
        self.ocr = OCRProcessor()
    
    def analyze_pdf(self, pdf_path: str, extract_tables: bool = True,
                   extract_images: bool = False) -> DocumentInfo:
        """
        Comprehensive PDF analysis.
        
        Args:
            pdf_path: Path to PDF file
            extract_tables: Whether to extract tables
            extract_images: Whether to process embedded images
            
        Returns:
            DocumentInfo with all extracted data
        """
        import time
        start_time = time.time()
        
        # Basic PDF info
        file_size = os.path.getsize(pdf_path)
        
        # Extract text using pdfplumber
        text_content = self._extract_text_with_pdfplumber(pdf_path)
        page_count = self._get_page_count(pdf_path)
        
        # If text extraction failed or minimal text, use OCR
        if len(text_content.strip()) < 100:
            ocr_texts = self.ocr.extract_text_from_pdf_images(pdf_path)
            text_content = '\n\n'.join(ocr_texts)
        
        # Extract tables
        tables = []
        if extract_tables:
            tables = self._extract_tables(pdf_path)
        
        # Detect language
        language = self._detect_language(text_content[:1000])
        
        # Extract entities
        entities = self._extract_entities(text_content)
        
        # Classify document
        classification, confidence = self._classify_document(text_content)
        
        processing_time = time.time() - start_time
        
        return DocumentInfo(
            filename=os.path.basename(pdf_path),
            file_type='PDF',
            file_size=file_size,
            page_count=page_count,
            text_content=text_content,
            extracted_tables=tables,
            entities=entities,
            classification=classification,
            confidence=confidence,
            language=language,
            processing_time=processing_time
        )
    
    def _extract_text_with_pdfplumber(self, pdf_path: str) -> str:
        """Extract text using pdfplumber."""
        try:
            import pdfplumber
            
            text_parts = []
            with pdfplumber.open(pdf_path) as pdf:
                for page in pdf.pages:
                    page_text = page.extract_text()
                    if page_text:
                        text_parts.append(page_text)
            
            return '\n\n'.join(text_parts)
        except Exception as e:
            return ""
    
    def _get_page_count(self, pdf_path: str) -> int:
        """Get number of pages in PDF."""
        try:
            from PyPDF2 import PdfReader
            reader = PdfReader(pdf_path)
            return len(reader.pages)
        except:
            return 0
    
    def _extract_tables(self, pdf_path: str) -> List[pd.DataFrame]:
        """Extract tables from PDF."""
        try:
            import pdfplumber
            import camelot
            
            tables = []
            
            # Try camelot first (better for complex tables)
            try:
                camelot_tables = camelot.read_pdf(pdf_path, pages='all')
                for table in camelot_tables:
                    df = table.df
                    if len(df) > 1:  # At least header + 1 row
                        tables.append(df)
            except:
                pass
            
            # Fallback to pdfplumber
            if not tables:
                with pdfplumber.open(pdf_path) as pdf:
                    for page in pdf.pages:
                        page_tables = page.extract_tables()
                        for table in page_tables:
                            if table:
                                df = pd.DataFrame(table[1:], columns=table[0])
                                tables.append(df)
            
            return tables
            
        except Exception as e:
            return []
    
    def _detect_language(self, text: str) -> str:
        """Detect document language."""
        try:
            from langdetect import detect
            return detect(text)
        except:
            return 'unknown'
    
    def _extract_entities(self, text: str) -> Dict[str, List[str]]:
        """Extract named entities from text."""
        entities = {
            'emails': [],
            'phones': [],
            'dates': [],
            'urls': [],
            'amounts': [],
            'organizations': []
        }
        
        # Email pattern
        email_pattern = r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b'
        entities['emails'] = list(set(re.findall(email_pattern, text)))
        
        # Phone pattern
        phone_pattern = r'\b(?:\+?\d{1,3}[-.]?)?\(?\d{3}\)?[-.]?\d{3}[-.]?\d{4}\b'
        entities['phones'] = list(set(re.findall(phone_pattern, text)))
        
        # Date patterns
        date_patterns = [
            r'\b\d{1,2}[/-]\d{1,2}[/-]\d{2,4}\b',
            r'\b\d{4}[/-]\d{1,2}[/-]\d{1,2}\b',
            r'\b(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\.?\s+\d{1,2},?\s+\d{4}\b'
        ]
        for pattern in date_patterns:
            entities['dates'].extend(re.findall(pattern, text, re.IGNORECASE))
        entities['dates'] = list(set(entities['dates']))
        
        # URL pattern
        url_pattern = r'https?://(?:[-\w.])+(?:[:\d]+)?(?:/(?:[\w/_.])*(?:\?(?:[\w&=%.])*)?(?:#(?:[\w.])*)?)?'
        entities['urls'] = list(set(re.findall(url_pattern, text)))
        
        # Amounts/money
        amount_pattern = r'\$?\d{1,3}(?:,\d{3})*(?:\.\d{2})?|\$?\d+\.\d{2}'
        entities['amounts'] = list(set(re.findall(amount_pattern, text)))
        
        return entities
    
    def _classify_document(self, text: str) -> Tuple[str, float]:
        """Classify document type based on content."""
        text_lower = text.lower()
        
        # Keywords for classification
        categories = {
            'invoice': ['invoice', 'bill', 'payment due', 'total amount', 'tax', 'subtotal'],
            'contract': ['agreement', 'contract', 'terms', 'parties', 'hereby', 'clause'],
            'resume': ['experience', 'education', 'skills', 'contact', 'objective', 'references'],
            'report': ['executive summary', 'findings', 'conclusion', 'analysis', 'recommendations'],
            'financial_statement': ['balance sheet', 'income statement', 'cash flow', 'assets', 'liabilities'],
            'receipt': ['receipt', 'purchase', 'transaction', 'paid', 'change', 'cashier']
        }
        
        scores = {}
        for category, keywords in categories.items():
            score = sum(1 for keyword in keywords if keyword in text_lower)
            scores[category] = score / len(keywords)
        
        # Get best match
        best_category = max(scores, key=scores.get)
        confidence = scores[best_category]
        
        if confidence < 0.1:
            best_category = 'general'
            confidence = 1.0
        
        return best_category, confidence


class DocumentClassifier:
    """Machine learning based document classification."""
    
    def __init__(self):
        self.model = None
        self.vectorizer = None
        self._load_model()
    
    def _load_model(self):
        """Load pre-trained classification model or create simple rule-based."""
        try:
            from sklearn.feature_extraction.text import TfidfVectorizer
            from sklearn.naive_bayes import MultinomialNB
            
            self.vectorizer = TfidfVectorizer(max_features=1000)
            self.model = MultinomialNB()
            
            # Note: In production, load pre-trained model
            # For now, use rule-based fallback
        except:
            self.model = None
    
    def classify(self, text: str) -> Dict[str, Any]:
        """
        Classify document using ML or rule-based approach.
        
        Returns:
            Classification results with probabilities
        """
        if self.model is None:
            # Rule-based classification
            return self._rule_based_classify(text)
        
        # ML-based classification
        # This would use the trained model in production
        return self._rule_based_classify(text)
    
    def _rule_based_classify(self, text: str) -> Dict[str, Any]:
        """Rule-based classification fallback."""
        text_lower = text.lower()
        
        # Scoring
        scores = {
            'financial': 0,
            'legal': 0,
            'technical': 0,
            'marketing': 0,
            'medical': 0,
            'academic': 0
        }
        
        # Financial keywords
        if any(kw in text_lower for kw in ['revenue', 'profit', 'loss', 'balance sheet', 'invoice', 'payment']):
            scores['financial'] += 2
        
        # Legal keywords
        if any(kw in text_lower for kw in ['agreement', 'contract', 'clause', 'party', 'liability', 'terms']):
            scores['legal'] += 2
        
        # Technical keywords
        if any(kw in text_lower for kw in ['api', 'database', 'algorithm', 'system', 'code', 'software']):
            scores['technical'] += 2
        
        # Marketing keywords
        if any(kw in text_lower for kw in ['campaign', 'brand', 'customer', 'market', 'promotion', 'seo']):
            scores['marketing'] += 2
        
        # Medical keywords
        if any(kw in text_lower for kw in ['patient', 'diagnosis', 'treatment', 'medical', 'symptom', 'prescription']):
            scores['medical'] += 2
        
        # Academic keywords
        if any(kw in text_lower for kw in ['research', 'study', 'abstract', 'methodology', 'conclusion', 'reference']):
            scores['academic'] += 2
        
        # Normalize scores
        total = sum(scores.values())
        if total > 0:
            probabilities = {k: v/total for k, v in scores.items()}
        else:
            probabilities = {k: 1/len(scores) for k in scores}
        
        best_category = max(probabilities, key=probabilities.get)
        
        return {
            'primary_category': best_category,
            'confidence': probabilities[best_category],
            'probabilities': probabilities,
            'method': 'rule_based'
        }


class SentimentAnalyzer:
    """Analyze sentiment in text documents."""
    
    def __init__(self):
        self.vader_available = self._check_vader()
    
    def _check_vader(self) -> bool:
        """Check if VADER sentiment analyzer is available."""
        try:
            from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer
            return True
        except:
            return False
    
    def analyze(self, text: str) -> Dict[str, Any]:
        """
        Analyze sentiment of text.
        
        Returns:
            Sentiment scores and interpretation
        """
        if self.vader_available:
            return self._analyze_with_vader(text)
        else:
            return self._analyze_with_rules(text)
    
    def _analyze_with_vader(self, text: str) -> Dict[str, Any]:
        """Analyze using VADER."""
        from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer
        
        analyzer = SentimentIntensityAnalyzer()
        scores = analyzer.polarity_scores(text)
        
        # Interpret
        compound = scores['compound']
        if compound >= 0.05:
            sentiment = 'positive'
        elif compound <= -0.05:
            sentiment = 'negative'
        else:
            sentiment = 'neutral'
        
        return {
            'sentiment': sentiment,
            'compound_score': compound,
            'positive': scores['pos'],
            'neutral': scores['neu'],
            'negative': scores['neg'],
            'confidence': abs(compound)
        }
    
    def _analyze_with_rules(self, text: str) -> Dict[str, Any]:
        """Simple rule-based sentiment analysis."""
        text_lower = text.lower()
        
        positive_words = ['good', 'great', 'excellent', 'positive', 'success', 'happy', 'best', 'improvement', 'gain', 'profit']
        negative_words = ['bad', 'poor', 'negative', 'failure', 'loss', 'problem', 'issue', 'decline', 'worst', 'risk']
        
        positive_count = sum(1 for word in positive_words if word in text_lower)
        negative_count = sum(1 for word in negative_words if word in text_lower)
        
        total = positive_count + negative_count
        if total == 0:
            return {'sentiment': 'neutral', 'confidence': 0.5, 'method': 'rule_based'}
        
        sentiment = 'positive' if positive_count > negative_count else 'negative' if negative_count > positive_count else 'neutral'
        confidence = max(positive_count, negative_count) / total
        
        return {
            'sentiment': sentiment,
            'confidence': confidence,
            'positive_words': positive_count,
            'negative_words': negative_count,
            'method': 'rule_based'
        }


class DocumentProcessor:
    """Main document processing orchestrator."""
    
    def __init__(self):
        self.pdf_analyzer = PDFAnalyzer()
        self.classifier = DocumentClassifier()
        self.sentiment_analyzer = SentimentAnalyzer()
    
    def process_document(self, file_path: str, 
                        options: Optional[Dict] = None) -> DocumentInfo:
        """
        Process any document type.
        
        Args:
            file_path: Path to document
            options: Processing options
            
        Returns:
            DocumentInfo with all extracted information
        """
        options = options or {}
        file_path = Path(file_path)
        
        if file_path.suffix.lower() == '.pdf':
            return self.pdf_analyzer.analyze_pdf(
                str(file_path),
                extract_tables=options.get('extract_tables', True),
                extract_images=options.get('extract_images', False)
            )
        
        elif file_path.suffix.lower() in ['.png', '.jpg', '.jpeg', '.tiff', '.bmp']:
            return self._process_image(str(file_path), options)
        
        elif file_path.suffix.lower() in ['.docx', '.doc']:
            return self._process_word(str(file_path), options)
        
        else:
            raise ValueError(f"Unsupported file type: {file_path.suffix}")
    
    def _process_image(self, image_path: str, options: Dict) -> DocumentInfo:
        """Process image document."""
        ocr = OCRProcessor()
        
        text = ocr.extract_text_from_image(image_path)
        
        entities = self.pdf_analyzer._extract_entities(text)
        classification, confidence = self.pdf_analyzer._classify_document(text)
        language = self.pdf_analyzer._detect_language(text)
        
        return DocumentInfo(
            filename=os.path.basename(image_path),
            file_type='Image',
            file_size=os.path.getsize(image_path),
            page_count=1,
            text_content=text,
            extracted_tables=[],
            entities=entities,
            classification=classification,
            confidence=confidence,
            language=language,
            processing_time=0
        )
    
    def _process_word(self, doc_path: str, options: Dict) -> DocumentInfo:
        """Process Word document."""
        try:
            import docx2txt
            
            text = docx2txt.process(doc_path)
            
            entities = self.pdf_analyzer._extract_entities(text)
            classification, confidence = self.pdf_analyzer._classify_document(text)
            language = self.pdf_analyzer._detect_language(text)
            
            return DocumentInfo(
                filename=os.path.basename(doc_path),
                file_type='Word',
                file_size=os.path.getsize(doc_path),
                page_count=0,
                text_content=text,
                extracted_tables=[],
                entities=entities,
                classification=classification,
                confidence=confidence,
                language=language,
                processing_time=0
            )
            
        except ImportError:
            raise ImportError("Install docx2txt: pip install docx2txt")
    
    def batch_process(self, file_paths: List[str], 
                     options: Optional[Dict] = None) -> List[DocumentInfo]:
        """Process multiple documents in batch."""
        results = []
        
        for file_path in file_paths:
            try:
                result = self.process_document(file_path, options)
                results.append(result)
            except Exception as e:
                print(f"Error processing {file_path}: {e}")
                continue
        
        return results
    
    def extract_to_dataframe(self, document_info: DocumentInfo) -> pd.DataFrame:
        """Convert document info to DataFrame for analysis."""
        data = {
            'filename': document_info.filename,
            'file_type': document_info.file_type,
            'file_size_kb': document_info.file_size / 1024,
            'page_count': document_info.page_count,
            'classification': document_info.classification,
            'confidence': document_info.confidence,
            'language': document_info.language,
            'text_length': len(document_info.text_content),
            'email_count': len(document_info.entities['emails']),
            'phone_count': len(document_info.entities['phones']),
            'date_count': len(document_info.entities['dates']),
            'table_count': len(document_info.extracted_tables),
            'processing_time': document_info.processing_time
        }
        
        return pd.DataFrame([data])


# Global instance
document_processor = DocumentProcessor()
