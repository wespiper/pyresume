"""
Date parsing utilities for resume text.
"""
import re
from datetime import date, datetime
from typing import Optional, Tuple
from dateutil import parser as dateutil_parser


class DateParser:
    """Parse various date formats commonly found in resumes."""
    
    # Common date patterns in resumes - ordered by Lever preference
    DATE_PATTERNS = [
        # YYYY-MM-DD or YYYY/MM/DD
        r'\b(\d{4})[-/](\d{1,2})[-/](\d{1,2})\b',
        # MM/DD/YYYY or MM-DD-YYYY
        r'\b(\d{1,2})[-/](\d{1,2})[-/](\d{4})\b',
        # MM/YYYY or MM-YYYY format (Lever preferred)
        r'\b(\d{1,2})[/-](\d{4})\b',
        # YYYY-MM or YYYY/MM format (ISO month)
        r'\b(\d{4})[-/](\d{1,2})\b',
        # Month Year formats (including Sept.)
        r'(?i)\b(jan|january|feb|february|mar|march|apr|april|may|jun|june|jul|july|aug|august|sep|sept|september|oct|october|nov|november|dec|december)\.?,?\s+(\d{4})\b',
        # Quarter formats (before bare YYYY so Q3 2021 is not matched as year-only)
        r'(?i)\bq([1-4])\s+(\d{4})\b',
        # Season formats (before bare YYYY)
        r'(?i)\b(spring|summer|fall|autumn|winter)\s+(\d{4})\b',
        # YYYY only
        r'\b((?:19|20)\d{2})\b',
    ]
    
    MONTH_MAPPING = {
        'jan': 1, 'january': 1,
        'feb': 2, 'february': 2,
        'mar': 3, 'march': 3,
        'apr': 4, 'april': 4,
        'may': 5,
        'jun': 6, 'june': 6,
        'jul': 7, 'july': 7,
        'aug': 8, 'august': 8,
        'sep': 9, 'sept': 9, 'september': 9,
        'oct': 10, 'october': 10,
        'nov': 11, 'november': 11,
        'dec': 12, 'december': 12,
    }
    
    @staticmethod
    def parse_date(date_str: str) -> Optional[date]:
        """
        Parse a date string and return a date object.
        
        Args:
            date_str: String containing a date
            
        Returns:
            Parsed date object or None if parsing fails
        """
        if not date_str or not isinstance(date_str, str):
            return None
        
        date_str = date_str.strip().lower()
        
        # Handle "present", "current", etc.
        if re.search(r'\b(present|current|now|ongoing)\b', date_str):
            return date.today()
        
        # Try explicit resume date patterns first so bare years, quarters, and
        # seasons do not inherit today's month/day from dateutil.
        for pattern in DateParser.DATE_PATTERNS:
            match = re.search(pattern, date_str)
            if match:
                try:
                    parsed_match = DateParser._parse_match(match, pattern)
                    if parsed_match is not None:
                        return parsed_match
                except (ValueError, TypeError):
                    continue
        
        # Fallback to dateutil only when a 4-digit year is present so plain
        # numbers in bullet text (e.g. "team of 8") do not become fake dates.
        if re.search(r'\b(?:19|20)\d{2}\b', date_str):
            try:
                parsed = dateutil_parser.parse(
                    date_str, default=datetime(1900, 1, 1), fuzzy=True
                )
                if 1900 <= parsed.year <= 2100:
                    return parsed.date()
            except (ValueError, TypeError, OverflowError):
                pass
        
        return None
    
    @staticmethod
    def _parse_match(match, pattern: str) -> Optional[date]:
        """Parse a regex match based on the pattern used."""
        groups = match.groups()
        
        if 'september' in pattern:  # Month Year format
            month_str, year_str = groups
            month = DateParser.MONTH_MAPPING.get(month_str.lower())
            year = int(year_str)
            if month and 1900 <= year <= 2100:
                return date(year, month, 1)
        
        elif len(groups) == 3:
            if len(groups[0]) == 4:  # YYYY-MM-DD
                year, month, day = int(groups[0]), int(groups[1]), int(groups[2])
            else:  # MM/DD/YYYY
                month, day, year = int(groups[0]), int(groups[1]), int(groups[2])
            if 1900 <= year <= 2100:
                return date(year, month, day)
        
        elif '[/-](\\d{4})' in pattern:  # MM/YYYY or MM-YYYY
            month, year = int(groups[0]), int(groups[1])
            if 1 <= month <= 12 and 1900 <= year <= 2100:
                return date(year, month, 1)
        
        elif '(\\d{4})[-/](\\d{1,2})' in pattern:  # YYYY-MM or YYYY/MM
            year, month = int(groups[0]), int(groups[1])
            if 1 <= month <= 12 and 1900 <= year <= 2100:
                return date(year, month, 1)
        
        elif 'q([1-4])' in pattern:  # Quarter format
            quarter_str, year_str = groups
            quarter = int(quarter_str)
            year = int(year_str)
            month = (quarter - 1) * 3 + 1  # Q1=Jan, Q2=Apr, Q3=Jul, Q4=Oct
            if 1900 <= year <= 2100:
                return date(year, month, 1)
        elif 'spring|summer' in pattern:  # Season format
            season_str, year_str = groups
            year = int(year_str)
            season_months = {
                'spring': 3, 'summer': 6, 'fall': 9, 'autumn': 9, 'winter': 12
            }
            month = season_months.get(season_str.lower(), 1)
            if 1900 <= year <= 2100:
                return date(year, month, 1)
        
        elif len(groups) == 1:  # Year only
            year = int(groups[0])
            if 1900 <= year <= 2100:
                return date(year, 1, 1)
        
        return None
    
    @staticmethod
    def extract_date_range(text: str) -> Tuple[Optional[date], Optional[date]]:
        """
        Extract start and end dates from text like "01/2020 - 03/2022".
        Lever prefers MM/YYYY format.
        
        Args:
            text: Text containing date range
            
        Returns:
            Tuple of (start_date, end_date)
        """
        range_split = re.split(
            r'\s+[–—-]\s+|[–—]|\s+(?:to|through|until)\s+|(?<=\d{4})-(?=(?:\d{1,2}[/-]\d{4}|(?:19|20)\d{2}|[A-Za-z]))',
            text.strip(),
            maxsplit=1,
            flags=re.IGNORECASE,
        )
        if len(range_split) == 2:
            start_date = DateParser.parse_date(range_split[0].strip())
            end_date = DateParser.parse_date(range_split[1].strip())
            if start_date or end_date:
                return start_date, end_date
        
        single_date = DateParser.parse_date(text)
        return single_date, None
    
    @staticmethod
    def is_current_position(text: str) -> bool:
        """
        Check if text indicates a current position.
        
        Args:
            text: Text to check
            
        Returns:
            True if position is current
        """
        current_indicators = [
            'present', 'current', 'now', 'ongoing', 'today',
            'currently', 'till date', 'to date'
        ]
        
        return any(indicator in text.lower() for indicator in current_indicators)