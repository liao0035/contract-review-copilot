"""Ingestion failures. Messages must never include document content."""


class IngestionError(Exception):
    pass


class UnsupportedFileTypeError(IngestionError):
    pass


class UnreadableDocumentError(IngestionError):
    pass


class EncryptedDocumentError(IngestionError):
    pass


class NoExtractableTextError(IngestionError):
    pass
