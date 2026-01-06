class MarketplaceException(Exception):
    """Base exception for marketplace errors."""
    pass


class RoomNotFoundError(MarketplaceException):
    """Raised when a room is not found."""
    pass


class RoomNotAvailableError(MarketplaceException):
    """Raised when a room is not available for the requested dates."""
    pass


class GuestOverlapError(MarketplaceException):
    """Raised when a guest already has a booking that overlaps with the requested dates."""
    pass


class BookingNotFoundError(MarketplaceException):
    """Raised when a booking is not found."""
    pass


class BookingAlreadyCancelledError(MarketplaceException):
    """Raised when trying to cancel an already cancelled booking."""
    pass


class BookingCannotBeCancelledError(MarketplaceException):
    """Raised when a booking cannot be cancelled (e.g., already started)."""
    pass


class UserNotFoundError(MarketplaceException):
    """Raised when a user is not found."""
    pass


class UserAlreadyExistsError(MarketplaceException):
    """Raised when trying to create a user that already exists."""
    pass


class MediaLimitExceededError(MarketplaceException):
    """Raised when media upload limits are exceeded."""
    pass


class InvalidMediaTypeError(MarketplaceException):
    """Raised when an invalid media type is uploaded."""
    pass


class FileTooLargeError(MarketplaceException):
    """Raised when an uploaded file exceeds size limits."""
    pass


class UnauthorizedError(MarketplaceException):
    """Raised when a user is not authorized to perform an action."""
    pass
