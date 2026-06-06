"""
ComplianceIQ — Client Management Endpoints
=============================================
"""

from __future__ import annotations

import uuid
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from backend.api.deps import PaginationParams, get_current_user
from backend.database import get_db
from backend.models.client import Client, ClientRegulatorMapping
from backend.models.user import User
from backend.schemas.client import ClientCreate, ClientList, ClientRead, ClientUpdate

router = APIRouter(prefix="/clients", tags=["Clients"])


@router.get("", response_model=ClientList)
async def list_clients(
    is_active: Optional[bool] = Query(None),
    search: Optional[str] = Query(None),
    pagination: PaginationParams = Depends(),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> ClientList:
    """List all clients with filtering and pagination."""
    query = select(Client)

    if is_active is not None:
        query = query.where(Client.is_active == is_active)
    if search:
        query = query.where(
            Client.name.ilike(f"%{search}%") | Client.email.ilike(f"%{search}%")
        )

    count_query = select(func.count()).select_from(query.subquery())
    total = (await db.execute(count_query)).scalar() or 0

    query = query.order_by(Client.created_at.desc()).offset(pagination.offset).limit(pagination.limit)
    result = await db.execute(query)
    clients = result.scalars().all()

    return ClientList(clients=list(clients), total=total)


@router.post("", response_model=ClientRead, status_code=201)
async def create_client(
    data: ClientCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> ClientRead:
    """Create a new client."""
    client = Client(
        name=data.name,
        email=data.email,
        phone=data.phone,
        whatsapp_number=data.whatsapp_number,
        telegram_chat_id=data.telegram_chat_id,
        industry=data.industry,
        tier=data.tier,
        notes=data.notes,
        metadata_=data.metadata_,
    )
    db.add(client)
    await db.flush()
    await db.refresh(client)

    # Create regulator mappings
    if data.regulator_ids:
        for reg_id in data.regulator_ids:
            mapping = ClientRegulatorMapping(
                client_id=client.id,
                regulator_id=reg_id,
            )
            db.add(mapping)

    await db.flush()
    await db.refresh(client)
    return client


@router.get("/{client_id}", response_model=ClientRead)
async def get_client(
    client_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> ClientRead:
    """Get a single client by ID."""
    result = await db.execute(select(Client).where(Client.id == client_id))
    client = result.scalar_one_or_none()
    if not client:
        raise HTTPException(status_code=404, detail="Client not found")
    return client


@router.patch("/{client_id}", response_model=ClientRead)
async def update_client(
    client_id: uuid.UUID,
    data: ClientUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> ClientRead:
    """Update a client."""
    result = await db.execute(select(Client).where(Client.id == client_id))
    client = result.scalar_one_or_none()

    if not client:
        raise HTTPException(status_code=404, detail="Client not found")

    update_fields = data.model_dump(exclude_unset=True, by_alias=True)
    for field, value in update_fields.items():
        if hasattr(client, field):
            setattr(client, field, value)

    await db.flush()
    await db.refresh(client)
    return client


@router.delete("/{client_id}", status_code=204)
async def delete_client(
    client_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> None:
    """Soft-delete a client (deactivate)."""
    result = await db.execute(select(Client).where(Client.id == client_id))
    client = result.scalar_one_or_none()

    if not client:
        raise HTTPException(status_code=404, detail="Client not found")

    client.is_active = False
    await db.flush()


@router.post("/{client_id}/recalculate-score")
async def recalculate_score(
    client_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
) -> dict:
    """Recalculate compliance score for a client."""
    from backend.services.compliance.score import ComplianceScoreCalculator

    score = await ComplianceScoreCalculator.calculate_client_score(str(client_id))
    return {"client_id": str(client_id), "compliance_score": score}
