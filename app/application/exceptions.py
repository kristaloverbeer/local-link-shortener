class BaseDatabaseError(Exception):
    """Custom database error"""

    pass


class RecordNotFoundError(BaseDatabaseError):
    """Record not found error"""

    pass


class DuplicateRecordError(BaseDatabaseError):
    """Duplicate record error"""

    pass


class UnexpectedDatabaseError(BaseDatabaseError):
    """Unexpected database error"""

    pass


class InvalidUrlException(Exception):
    """Invalud Url error"""

    pass
