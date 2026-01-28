"""
Custom exception hierarchy for AutoGenPub+ backend
Provides specific exceptions for different failure scenarios
"""

from typing import Optional, Any


class AutoGenPubException(Exception):
    """Base exception for all AutoGenPub+ errors"""
    
    def __init__(self, message: str, details: Optional[Any] = None):
        self.message = message
        self.details = details
        super().__init__(self.message)


# ============================================================================
# Data Access Exceptions
# ============================================================================

class DataNotFoundError(AutoGenPubException):
    """Resource not found in data source"""
    pass


class AuthorNotFoundError(DataNotFoundError):
    """Author not found in Scopus"""
    pass


class PublicationNotFoundError(DataNotFoundError):
    """Publication/Abstract not found"""
    pass


class AffiliationNotFoundError(DataNotFoundError):
    """Affiliation not found"""
    pass


# ============================================================================
# External API Exceptions
# ============================================================================

class ExternalAPIError(AutoGenPubException):
    """Base class for external API failures"""
    pass


class ScopusAPIError(ExternalAPIError):
    """Scopus API error"""
    pass


class QuotaExceededError(ScopusAPIError):
    """API quota exceeded (HTTP 429)"""
    
    def __init__(self, message: str, reset_time: Optional[str] = None):
        self.reset_time = reset_time
        super().__init__(message, {"reset_time": reset_time})


class UnauthorizedError(ScopusAPIError):
    """API key invalid or insufficient privileges (HTTP 401)"""
    pass


class ServerError(ScopusAPIError):
    """Server-side error (HTTP 5xx)"""
    
    def __init__(self, status_code: int, message: str = "Server error"):
        self.status_code = status_code
        super().__init__(f"{message} (HTTP {status_code})", {"status_code": status_code})


class GeminiAPIError(ExternalAPIError):
    """Gemini API error"""
    pass


class GeminiQuotaExceededError(GeminiAPIError):
    """Gemini rate limit or quota exceeded"""
    
    def __init__(self, message: str, retry_after: Optional[int] = None):
        self.retry_after = retry_after
        super().__init__(message, {"retry_after": retry_after})


class ContentBlockedError(GeminiAPIError):
    """Gemini blocked content due to safety filters"""
    pass


class TokenLimitExceededError(GeminiAPIError):
    """Input exceeds token limit"""
    
    def __init__(self, token_count: int, max_tokens: int):
        self.token_count = token_count
        self.max_tokens = max_tokens
        super().__init__(
            f"Token count ({token_count}) exceeds limit ({max_tokens})",
            {"token_count": token_count, "max_tokens": max_tokens}
        )


# ============================================================================
# Network Exceptions
# ============================================================================

class NetworkError(AutoGenPubException):
    """Network-related errors"""
    pass


class TimeoutError(NetworkError):
    """Request timeout"""
    pass


class ConnectionError(NetworkError):
    """Cannot connect to service"""
    pass


# ============================================================================
# Validation Exceptions
# ============================================================================

class ValidationError(AutoGenPubException):
    """Input validation failed"""
    pass


class InvalidQueryError(ValidationError):
    """Invalid search query syntax"""
    pass


class InvalidIdentifierError(ValidationError):
    """Invalid ID format"""
    pass


# ============================================================================
# Configuration Exceptions
# ============================================================================

class ConfigurationError(AutoGenPubException):
    """Configuration error"""
    pass


class MissingAPIKeyError(ConfigurationError):
    """Required API key is missing"""
    pass


# ============================================================================
# Cache Exceptions
# ============================================================================

class CacheError(AutoGenPubException):
    """Cache operation failed"""
    pass
