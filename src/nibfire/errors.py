class ForgeError(Exception):
    """Stable public error with machine-readable context."""

    def __init__(self, code, message, **details):
        super().__init__(message)
        self.code = code
        self.message = message
        self.details = details
