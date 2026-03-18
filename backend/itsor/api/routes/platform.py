import os
import socket
from datetime import datetime, timezone
from typing import Any
from urllib.parse import urlparse
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from pydantic import BaseModel, Field
from sqlalchemy import text
from sqlalchemy.orm import Session

from itsor.api.deps import CurrentUser as User, get_current_user
from itsor.infrastructure.database.sqlalchemy import get_db

router = APIRouter(tags=["platform"])

_SERVICE_STARTED_AT = datetime.now(timezone.utc)

_TASK_STORE: dict[str, dict[str, Any]] = {}
_DEVICE_STORE: dict[str, dict[str, Any]] = {}
_SITE_STORE: dict[str, dict[str, Any]] = {}
_NETWORK_STORE: dict[str, dict[str, Any]] = {}
_ASSET_STORE: dict[str, dict[str, Any]] = {}
_AUDIT_EVENTS: list[dict[str, Any]] = []
_ACTIVITY_LOG: list[dict[str, Any]] = []


def get_audit_events_store() -> list[dict[str, Any]]:
    return _AUDIT_EVENTS


def get_activity_log_store() -> list[dict[str, Any]]:
    return _ACTIVITY_LOG


class ResourceBody(BaseModel):
    name: str | None = None
    data: dict[str, Any] = Field(default_factory=dict)


class ResourceResponse(BaseModel):
    id: str
    name: str | None = None
    data: dict[str, Any] = Field(default_factory=dict)


class DevicesBulkRequest(BaseModel):
    create: list[ResourceBody] = []
    patch: list[dict[str, Any]] = []
    delete: list[str] = []


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _record_event(collection: list[dict[str, Any]], event_type: str, detail: dict[str, Any]) -> None:
    collection.append(
        {
            "timestamp": _utc_now_iso(),
            "event": event_type,
            **detail,
        }
    )


def _list_records(store: dict[str, dict[str, Any]]) -> list[dict[str, Any]]:
    return list(store.values())


def _create_record(store: dict[str, dict[str, Any]], body: ResourceBody, resource: str) -> dict[str, Any]:
    record_id = f"{resource}_{uuid4().hex[:10]}"
    record: dict[str, Any] = {
        "id": record_id,
        "name": body.name,
        "data": dict(body.data),
    }
    store[record_id] = record
    _record_event(_AUDIT_EVENTS, f"{resource}.create", {"resource": resource, "id": record_id})
    _record_event(_ACTIVITY_LOG, f"{resource}.create", {"resource": resource, "id": record_id})
    return record


def _get_record(store: dict[str, dict[str, Any]], record_id: str, singular_name: str) -> dict[str, Any]:
    record = store.get(record_id)
    if not record:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"{singular_name} not found")
    return record


def _patch_record(
    store: dict[str, dict[str, Any]],
    record_id: str,
    body: ResourceBody,
    resource: str,
    singular_name: str,
) -> dict[str, Any]:
    record = _get_record(store, record_id, singular_name)
    if body.name is not None:
        record["name"] = body.name
    if body.data:
        record_data = dict(record.get("data") or {})
        record_data.update(body.data)
        record["data"] = record_data
    _record_event(_AUDIT_EVENTS, f"{resource}.patch", {"resource": resource, "id": record_id})
    _record_event(_ACTIVITY_LOG, f"{resource}.patch", {"resource": resource, "id": record_id})
    return record


def _delete_record(store: dict[str, dict[str, Any]], record_id: str, resource: str, singular_name: str) -> None:
    if record_id not in store:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"{singular_name} not found")
    del store[record_id]
    _record_event(_AUDIT_EVENTS, f"{resource}.delete", {"resource": resource, "id": record_id})
    _record_event(_ACTIVITY_LOG, f"{resource}.delete", {"resource": resource, "id": record_id})


def _tcp_connectivity_check(service_url: str, *, default_port: int, timeout_seconds: float = 1.0) -> bool:
    parsed = urlparse(service_url)
    host = parsed.hostname
    if not host:
        return False

    port = parsed.port or default_port
    try:
        with socket.create_connection((host, port), timeout=timeout_seconds):
            return True
    except OSError:
        return False


def _message_bus_url() -> str:
    for name in ("MESSAGE_BUS_URL", "BROKER_URL", "AMQP_URL"):
        value = os.getenv(name, "").strip()
        if value:
            return value
    return ""


@router.get("/ready")
def readiness_check(db: Session = Depends(get_db)) -> dict[str, str]:
    db_status = "disconnected"
    try:
        db.execute(text("SELECT 1"))
        db_status = "connected"
    except Exception:
        db_status = "disconnected"

    redis_url = os.getenv("REDIS_URL", "").strip()
    if not redis_url:
        redis_status = "not_configured"
    else:
        redis_status = "connected" if _tcp_connectivity_check(redis_url, default_port=6379) else "disconnected"

    message_bus_url = _message_bus_url()
    if not message_bus_url:
        message_bus_status = "not_configured"
    else:
        message_bus_status = "connected" if _tcp_connectivity_check(message_bus_url, default_port=5672) else "disconnected"

    dependency_states = (db_status, redis_status, message_bus_status)
    status_value = "ready" if "disconnected" not in dependency_states else "degraded"
    return {
        "status": status_value,
        "database": db_status,
        "redis": redis_status,
        "message_bus": message_bus_status,
    }


@router.get("/search")
def search(q: str = Query(min_length=1), limit: int = Query(default=50, ge=1, le=200)):
    query = q.lower().strip()

    def _filter(items: list[dict[str, Any]]) -> list[dict[str, Any]]:
        return [
            item
            for item in items
            if query in str(item.get("id", "")).lower() or query in str(item.get("name", "")).lower()
        ][:limit]

    users: list[dict[str, Any]] = []
    return {
        "devices": _filter(_list_records(_DEVICE_STORE)),
        "users": users,
        "sites": _filter(_list_records(_SITE_STORE)),
        "networks": _filter(_list_records(_NETWORK_STORE)),
        "assets": _filter(_list_records(_ASSET_STORE)),
    }


@router.get("/devices", response_model=list[ResourceResponse], tags=["devices"])
def list_devices(_: User = Depends(get_current_user)):
    return _list_records(_DEVICE_STORE)


@router.post("/devices", response_model=ResourceResponse, status_code=status.HTTP_201_CREATED, tags=["devices"])
def create_device(body: ResourceBody, _: User = Depends(get_current_user)):
    return _create_record(_DEVICE_STORE, body, "device")


@router.get("/devices/{device_id}", response_model=ResourceResponse, tags=["devices"])
def get_device(device_id: str, _: User = Depends(get_current_user)):
    return _get_record(_DEVICE_STORE, device_id, "Device")


@router.patch("/devices/{device_id}", response_model=ResourceResponse, tags=["devices"])
def patch_device(device_id: str, body: ResourceBody, _: User = Depends(get_current_user)):
    return _patch_record(_DEVICE_STORE, device_id, body, "device", "Device")


@router.delete("/devices/{device_id}", status_code=status.HTTP_204_NO_CONTENT, tags=["devices"])
def delete_device(device_id: str, _: User = Depends(get_current_user)):
    _delete_record(_DEVICE_STORE, device_id, "device", "Device")
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post("/devices/bulk", tags=["devices"])
def bulk_create_devices(body: list[ResourceBody], _: User = Depends(get_current_user)) -> dict[str, Any]:
    created = [_create_record(_DEVICE_STORE, item, "device") for item in body]
    return {"created": created, "count": len(created)}


@router.patch("/devices/bulk", tags=["devices"])
def bulk_patch_devices(body: DevicesBulkRequest, _: User = Depends(get_current_user)) -> dict[str, Any]:
    patched: list[dict[str, Any]] = []
    for item in body.patch:
        target_id = str(item.get("id") or "").strip()
        if not target_id:
            continue
        body_data = ResourceBody(
            name=item.get("name"),
            data=dict(item.get("data") or {}),
        )
        patched.append(_patch_record(_DEVICE_STORE, target_id, body_data, "device", "Device"))
    return {"patched": patched, "count": len(patched)}


@router.delete("/devices/bulk", tags=["devices"])
def bulk_delete_devices(body: DevicesBulkRequest, _: User = Depends(get_current_user)) -> dict[str, int]:
    deleted = 0
    for target_id in body.delete:
        if target_id in _DEVICE_STORE:
            _delete_record(_DEVICE_STORE, target_id, "device", "Device")
            deleted += 1
    return {"deleted": deleted}


@router.get("/sites", response_model=list[ResourceResponse], tags=["sites"])
def list_sites(_: User = Depends(get_current_user)):
    return _list_records(_SITE_STORE)


@router.post("/sites", response_model=ResourceResponse, status_code=status.HTTP_201_CREATED, tags=["sites"])
def create_site(body: ResourceBody, _: User = Depends(get_current_user)):
    return _create_record(_SITE_STORE, body, "site")


@router.get("/sites/{site_id}", response_model=ResourceResponse, tags=["sites"])
def get_site(site_id: str, _: User = Depends(get_current_user)):
    return _get_record(_SITE_STORE, site_id, "Site")


@router.patch("/sites/{site_id}", response_model=ResourceResponse, tags=["sites"])
def patch_site(site_id: str, body: ResourceBody, _: User = Depends(get_current_user)):
    return _patch_record(_SITE_STORE, site_id, body, "site", "Site")


@router.delete("/sites/{site_id}", status_code=status.HTTP_204_NO_CONTENT, tags=["sites"])
def delete_site(site_id: str, _: User = Depends(get_current_user)):
    _delete_record(_SITE_STORE, site_id, "site", "Site")
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/networks", response_model=list[ResourceResponse], tags=["networks"])
def list_networks(_: User = Depends(get_current_user)):
    return _list_records(_NETWORK_STORE)


@router.post("/networks", response_model=ResourceResponse, status_code=status.HTTP_201_CREATED, tags=["networks"])
def create_network(body: ResourceBody, _: User = Depends(get_current_user)):
    return _create_record(_NETWORK_STORE, body, "network")


@router.get("/networks/{network_id}", response_model=ResourceResponse, tags=["networks"])
def get_network(network_id: str, _: User = Depends(get_current_user)):
    return _get_record(_NETWORK_STORE, network_id, "Network")


@router.patch("/networks/{network_id}", response_model=ResourceResponse, tags=["networks"])
def patch_network(network_id: str, body: ResourceBody, _: User = Depends(get_current_user)):
    return _patch_record(_NETWORK_STORE, network_id, body, "network", "Network")


@router.delete("/networks/{network_id}", status_code=status.HTTP_204_NO_CONTENT, tags=["networks"])
def delete_network(network_id: str, _: User = Depends(get_current_user)):
    _delete_record(_NETWORK_STORE, network_id, "network", "Network")
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/assets", response_model=list[ResourceResponse], tags=["assets"])
def list_assets(_: User = Depends(get_current_user)):
    return _list_records(_ASSET_STORE)


@router.post("/assets", response_model=ResourceResponse, status_code=status.HTTP_201_CREATED, tags=["assets"])
def create_asset(body: ResourceBody, _: User = Depends(get_current_user)):
    return _create_record(_ASSET_STORE, body, "asset")


@router.get("/assets/{asset_id}", response_model=ResourceResponse, tags=["assets"])
def get_asset(asset_id: str, _: User = Depends(get_current_user)):
    return _get_record(_ASSET_STORE, asset_id, "Asset")


@router.patch("/assets/{asset_id}", response_model=ResourceResponse, tags=["assets"])
def patch_asset(asset_id: str, body: ResourceBody, _: User = Depends(get_current_user)):
    return _patch_record(_ASSET_STORE, asset_id, body, "asset", "Asset")


@router.delete("/assets/{asset_id}", status_code=status.HTTP_204_NO_CONTENT, tags=["assets"])
def delete_asset(asset_id: str, _: User = Depends(get_current_user)):
    _delete_record(_ASSET_STORE, asset_id, "asset", "Asset")
    return Response(status_code=status.HTTP_204_NO_CONTENT)
