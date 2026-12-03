"""Errors of an import. Every message is shown to the user as it is."""


class FileImportError(Exception):
    pass


class FileTooLarge(FileImportError):
    pass


class UnsupportedFileType(FileImportError):
    pass


class UnreadableFile(FileImportError):
    pass


class TooManyPages(FileImportError):
    pass


class DailyLimitReached(FileImportError):
    pass


class ImportUnavailable(FileImportError):
    pass


class ImportNotFound(FileImportError):
    pass


class ExtractionFailed(FileImportError):
    pass
