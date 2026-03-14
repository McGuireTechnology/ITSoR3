import ulid
from sqlalchemy import JSON, Column, DateTime, String, Text, func
from sqlalchemy.dialects.postgresql import JSONB

from itsor.infrastructure.database.sqlalchemy.models.auth import Base


class OscalImportSourceModel(Base):
    __tablename__ = "oscal_import_sources"

    id = Column(String(36), primary_key=True, default=lambda: str(ulid.new()))
    document_type = Column(String(64), nullable=False, index=True)
    source_filename = Column(String(255), nullable=False)
    source_format = Column(String(16), nullable=False)
    source_content = Column(Text, nullable=False)
    parsed_content_json = Column(JSON().with_variant(JSONB, "postgresql"), nullable=False, default=dict)
    title = Column(String(255), nullable=True)
    imported_document_id = Column(String(36), nullable=True, index=True)
    status = Column(String(32), nullable=False, default="processed")
    last_error = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())
    updated_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now())


__all__ = ["OscalImportSourceModel"]
