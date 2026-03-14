import json
from pathlib import Path
from typing import Any, cast
import xml.etree.ElementTree as ET

import yaml
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from itsor.api.deps import get_current_user, get_db, get_oscal_document_use_cases
from itsor.api.schemas.oscal import OscalImportCreate, OscalImportResponse, OscalImportResult
from itsor.application.use_cases.oscal import OscalDocumentUseCases
from itsor.infrastructure.database.sqlalchemy.models.oscal import OscalImportSourceModel


router = APIRouter(prefix="/imports", tags=["oscal.imports"], dependencies=[Depends(get_current_user)])


def _detect_source_format(file_name: str, source_content: str) -> str:
    extension = Path(file_name).suffix.lower()
    if extension in {".json", ".oscal"}:
        return "json"
    if extension in {".yaml", ".yml"}:
        return "yaml"
    if extension == ".xml":
        return "xml"

    trimmed = source_content.lstrip()
    if trimmed.startswith("{"):
        return "json"
    if trimmed.startswith("<"):
        return "xml"
    return "yaml"


def _as_string_key_dict(payload: dict[Any, Any]) -> dict[str, Any]:
    return {str(key): value for key, value in payload.items()}


def _xml_to_dict(element: ET.Element) -> Any:
    children = list(element)
    attributes = {f"@{key}": value for key, value in element.attrib.items()}

    if not children:
        text = (element.text or "").strip()
        if attributes:
            if text:
                attributes["#text"] = text
            return attributes
        return text

    node: dict[str, Any] = dict(attributes)
    grouped: dict[str, list[Any]] = {}
    for child in children:
        grouped.setdefault(child.tag, []).append(_xml_to_dict(child))

    for tag, values in grouped.items():
        node[tag] = values[0] if len(values) == 1 else values

    text = (element.text or "").strip()
    if text:
        node["#text"] = text
    return node


def _parse_source_payload(file_name: str, source_content: str) -> tuple[str, dict[str, Any]]:
    source_format = _detect_source_format(file_name, source_content)
    try:
        if source_format == "json":
            parsed = json.loads(source_content)
        elif source_format == "xml":
            root = ET.fromstring(source_content)
            parsed = {root.tag: _xml_to_dict(root)}
        else:
            parsed = yaml.safe_load(source_content)
    except Exception as exc:
        raise ValueError(f"Unable to parse OSCAL {source_format.upper()} content: {exc}") from exc

    if not isinstance(parsed, dict):
        raise ValueError("Imported OSCAL source must parse to an object")

    normalized_payload = _as_string_key_dict(cast(dict[Any, Any], parsed))
    return source_format, normalized_payload


def _to_import_response(row: OscalImportSourceModel) -> OscalImportResponse:
    record = cast(Any, row)
    return OscalImportResponse(
        id=str(record.id),
        document_type=str(record.document_type),
        source_filename=str(record.source_filename),
        source_format=str(record.source_format),
        title=record.title,
        imported_document_id=record.imported_document_id,
        status=str(record.status),
        last_error=record.last_error,
        created_at=record.created_at,
        updated_at=record.updated_at,
    )


@router.get("/", response_model=list[OscalImportResponse])
def list_import_records(db: Session = Depends(get_db)):
    rows = db.query(OscalImportSourceModel).order_by(OscalImportSourceModel.created_at.desc()).all()
    return rows


@router.get("/{import_id}", response_model=OscalImportResult)
def get_import_record(import_id: str, db: Session = Depends(get_db)):
    row = db.query(OscalImportSourceModel).filter(OscalImportSourceModel.id == import_id).first()
    if row is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="OSCAL import record not found")

    return OscalImportResult(
        import_record=_to_import_response(row),
        parsed_content=dict(getattr(cast(Any, row), "parsed_content_json", {}) or {}),
    )


@router.post("/{document_type}", response_model=OscalImportResult, status_code=status.HTTP_201_CREATED)
def create_import_record(
    document_type: str,
    body: OscalImportCreate,
    db: Session = Depends(get_db),
    use_cases: OscalDocumentUseCases = Depends(get_oscal_document_use_cases),
):
    try:
        source_format, parsed_content = _parse_source_payload(body.source_filename, body.source_content)
        created_document = use_cases.create_document(
            document_type=document_type,
            content_json=parsed_content,
            title=body.title,
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))

    row = OscalImportSourceModel(
        document_type=document_type.strip().lower(),
        source_filename=body.source_filename,
        source_format=source_format,
        source_content=body.source_content,
        parsed_content_json=parsed_content,
        title=body.title,
        imported_document_id=str(created_document.id),
        status="processed",
        last_error=None,
    )
    db.add(row)
    db.commit()
    db.refresh(row)

    return OscalImportResult(import_record=_to_import_response(row), parsed_content=parsed_content)


@router.post("/{import_id}/reprocess", response_model=OscalImportResult)
def reprocess_import_record(
    import_id: str,
    db: Session = Depends(get_db),
    use_cases: OscalDocumentUseCases = Depends(get_oscal_document_use_cases),
):
    row = db.query(OscalImportSourceModel).filter(OscalImportSourceModel.id == import_id).first()
    if row is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="OSCAL import record not found")

    try:
        row_any = cast(Any, row)
        source_format, parsed_content = _parse_source_payload(str(row_any.source_filename), str(row_any.source_content))

        current_document = None
        if row_any.imported_document_id:
            current_document = use_cases.get_document(str(row_any.imported_document_id))

        if current_document is None:
            created_document = use_cases.create_document(
                document_type=str(row_any.document_type),
                content_json=parsed_content,
                title=row_any.title,
            )
            row_any.imported_document_id = str(created_document.id)
        else:
            updated_document = use_cases.replace_document(
                document_id=str(row_any.imported_document_id),
                document_type=str(row_any.document_type),
                content_json=parsed_content,
                title=row_any.title,
            )
            row_any.imported_document_id = str(updated_document.id)

        row_any.source_format = source_format
        row_any.parsed_content_json = parsed_content
        row_any.status = "processed"
        row_any.last_error = None
        db.add(row)
        db.commit()
        db.refresh(row)
        return OscalImportResult(import_record=_to_import_response(row), parsed_content=parsed_content)
    except ValueError as exc:
        row_any = cast(Any, row)
        row_any.status = "failed"
        row_any.last_error = str(exc)
        db.add(row)
        db.commit()
        db.refresh(row)
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))
