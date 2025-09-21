class DatabaseError(Exception):
    """Custom database error"""
    pass

class RecordNotFoundError(DatabaseError):
    """Record not found error"""
    pass

class DuplicateRecordError(DatabaseError):
    """Duplicate record error"""
    pass
