from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, Field


class OscalImportCreate(BaseModel):
    source_filename: str = Field(min_length=1, max_length=255)
    source_content: str = Field(min_length=1)
    title: str | None = Field(default=None, max_length=255)


class OscalImportResponse(BaseModel):
    id: str
    document_type: str
    source_filename: str
    source_format: Literal["json", "yaml", "xml"] | str
    title: str | None = None
    imported_document_id: str | None = None
    status: str
    last_error: str | None = None
    created_at: datetime | None = None
    updated_at: datetime | None = None

    model_config = {"from_attributes": True, "populate_by_name": True}


class OscalImportResult(BaseModel):
    import_record: OscalImportResponse
    parsed_content: dict[str, Any]
