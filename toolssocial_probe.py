"""
CAPITAL FOUNDRY - PAIN DISCOVERY ENGINE
Purpose: Systematically identify acute pain points through social listening
Architectural Principle: Defensive data collection with deduplication and validation
"""
import json
import re
import logging
import hashlib
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass, asdict
import pandas as pd

# Import after bootstrap ensures dependencies exist
try:
    import firebase_admin
    from firebase_admin import credentials, firestore, exceptions
    from firebase_admin.firestore import SERVER_TIMESTAMP
except ImportError as e:
    logging.error(f"Firebase import failed: {e}")
    # Create mock for development
    SERVER_TIMESTAMP = datetime.now()

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

@dataclass
class PainPoint:
    """Structured pain point data with validation"""
    text: str
    source: str  # 'twitter', 'instagram', 'interview', 'manual'
    confidence: float  # 0.0 to 1.0
    tags: List[str]
    raw_context: Optional[str] = None
    user_demographic: Optional[str] = None
    frequency_hint: Optional[str] = None  # 'daily', 'weekly', 'monthly'
    timestamp: Optional[datetime] = None
    pain_hash: Optional[str] = None
    
    def __post_init__(self):
        """Compute deduplication hash after initialization"""
        if not self.timestamp:
            self.timestamp = datetime.now()
        
        # Create deterministic hash for deduplication
        hash_input = f"{self.text.lower()}{self.source}{''.join(sorted(self.tags))}"
        self.pain_hash = hashlib.sha256(hash_input.encode()).hexdigest()[:16]
        
        # Validate confidence range
        if not 0.0 <= self.confidence <= 1.0:
            raise ValueError(f"Confidence {self.confidence} outside valid range [0.0, 1.0]")

class PainPointProbe:
    """Orchestrates pain point discovery with multiple fallback strategies"""
    
    # Enhanced pain patterns with weights
    PAIN_PATTERNS = {
        'manual_work': {
            'patterns': [r'manual(?:ly)?\s+(?:data\s+)?entry', r'by\s+hand', r'copy\s+paste'],
            'weight': 1.0,
            'tags': ['automation', 'data-entry']
        },
        'time_waste': {
            'patterns': [r'waste\s+time', r'takes\s+(?:too\s+)?long', r'hours\s+every'],
            'weight': 0.9,
            'tags': ['efficiency', 'time-management']
        },
        'formatting': {
            'patterns': [r'formatting', r'clean(?:ing)?\s+up', r'reformat'],
            'weight': 0.8,
            'tags': ['data-cleaning', 'formatting']
        },
        'export_import': {
            'patterns': [r'export.*import', r'copy.*between', r'migrat(?:e|ing)'],
            'weight': 0.7,
            'tags': ['data-migration', 'integration']
        }
    }
    
    def __init__(self, firebase_cred_path: str = 'data/serviceAccountKey.json'):
        """
        Initialize probe with Firebase connection
        
        Args:
            firebase_cred_path: Path to Firebase credentials JSON
        """
        self.firebase_initialized = False
        self.db = None
        
        try:
            # Initialize Firebase only if credentials exist
            if Path(firebase_cred_path).exists() and Path(firebase_cred_path).stat().st_size > 10:
                cred = credentials.Certificate(firebase_cred_path)
                firebase_admin.initialize_app(cred)
                self.db = firestore.client()
                self.firebase_initialized = True
                logger.info("Firebase initialized successfully")
            else:
                logger.warning(f"Firebase credentials not found at {firebase_cred_path}, using local storage")
                self.firebase_initialized = False
                
        except Exception as e:
            logger.error(f"Firebase initialization failed: {e}")
            self.firebase_initialized = False
    
    def _calculate_pain_score(self, text: str) -> Tuple[float, List[str]]:
        """
        Calculate pain score based on pattern matching
        
        Args:
            text: Text to analyze
            
        Returns:
            Tuple of (score 0-1, matched tags)
        """
        score = 0.0
        matched_tags = []
        
        text_lower = text.lower()
        
        for category, config in self.PAIN_PATTERNS.items():
            for pattern in config['patterns']:
                if re