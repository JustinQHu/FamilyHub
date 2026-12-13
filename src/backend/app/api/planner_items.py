from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List

from app.database import get_db
from app.activity import record_family_event
from app.depends import get_current_user, get_current_family, get_planner_app, require_family_owner
from app.crud import (
    create_planner_item, get_planner_item, get_family_planner_items,
    update_planner_item, delete_planner_item, mark_planner_item_complete,
    reset_planner_item, get_planner_item_completions, get_user_by_id
)
from app.schemas import (
    PlannerItemCreate, PlannerItemUpdate, PlannerItemResponse, 
    PlannerItemDetailResponse, ErrorResponse
)
from app.models import User

router = APIRouter(prefix="/planner/items", tags=["planner-items"])


@router.post("", response_model=PlannerItemResponse, status_code=status.HTTP_201_CREATED)
def create_item(
    item: PlannerItemCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    family_info = Depends(get_current_family),
    planner_app = Depends(get_planner_app)
):
    """Create a new planner item for the family."""
    family = family_info["family"]
    
    db_item = create_planner_item(
        db=db,
        family_id=family.id,
        app_id=planner_app.id,
        description=item.description,
        created_by_id=current_user.id,
        category=item.category,
        commit=False
    )
    record_family_event(db, family.id, current_user.id, "planner.created", db_item.id, planner_app.id, "planner")
    db.commit()
    
    created_by = get_user_by_id(db, db_item.created_by_id)
    
    return {
        "id": db_item.id,
        "description": db_item.description,
        "category": db_item.category,
        "status": db_item.status,
        "completionCount": db_item.completion_count,
        "createdByEmail": created_by.email,
        "lastCompletedByEmail": None,
        "lastCompletedAt": db_item.last_completed_at,
        "createdAt": db_item.created_at,
        "updatedAt": db_item.updated_at
    }


@router.get("", response_model=List[PlannerItemResponse])
def list_items(
    status: str = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    family_info = Depends(get_current_family),
    planner_app = Depends(get_planner_app)
):
    """List all planner items for the family, optionally filtered by status."""
    family = family_info["family"]
    items = get_family_planner_items(db, family.id, planner_app.id, status)
    
    result = []
    for db_item in items:
        created_by = get_user_by_id(db, db_item.created_by_id)
        last_completed_by_email = None
        if db_item.last_completed_by_id:
            last_completed_by = get_user_by_id(db, db_item.last_completed_by_id)
            last_completed_by_email = last_completed_by.email if last_completed_by else None
        
        result.append({
            "id": db_item.id,
            "description": db_item.description,
            "category": db_item.category,
            "status": db_item.status,
            "completionCount": db_item.completion_count,
            "createdByEmail": created_by.email,
            "lastCompletedByEmail": last_completed_by_email,
            "lastCompletedAt": db_item.last_completed_at,
            "createdAt": db_item.created_at,
            "updatedAt": db_item.updated_at
        })
    
    return result


@router.get("/{item_id}", response_model=PlannerItemDetailResponse)
def get_item(
    item_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    family_info = Depends(get_current_family),
    planner_app = Depends(get_planner_app)
):
    """Get a specific planner item with its completion history."""
    family = family_info["family"]
    db_item = get_planner_item(db, item_id)
    
    if not db_item or db_item.family_id != family.id or db_item.app_id != planner_app.id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Planner item not found"
        )
    
    created_by = get_user_by_id(db, db_item.created_by_id)
    last_completed_by_email = None
    if db_item.last_completed_by_id:
        last_completed_by = get_user_by_id(db, db_item.last_completed_by_id)
        last_completed_by_email = last_completed_by.email if last_completed_by else None
    
    completions = get_planner_item_completions(db, item_id)
    completion_list = []
    for completion in completions:
        completed_by = get_user_by_id(db, completion.completed_by_id)
        completion_list.append({
            "completedByEmail": completed_by.email if completed_by else "Unknown",
            "completedAt": completion.completed_at
        })
    
    return {
        "id": db_item.id,
        "description": db_item.description,
        "category": db_item.category,
        "status": db_item.status,
        "completionCount": db_item.completion_count,
        "createdByEmail": created_by.email,
        "lastCompletedByEmail": last_completed_by_email,
        "lastCompletedAt": db_item.last_completed_at,
        "createdAt": db_item.created_at,
        "updatedAt": db_item.updated_at,
        "completions": completion_list
    }


@router.put("/{item_id}", response_model=PlannerItemResponse)
def update_item(
    item_id: str,
    item_update: PlannerItemUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    family_info = Depends(get_current_family),
    planner_app = Depends(get_planner_app),
    owner = Depends(require_family_owner)
):
    """Update a planner item."""
    family = family_info["family"]
    db_item = get_planner_item(db, item_id)
    
    if not db_item or db_item.family_id != family.id or db_item.app_id != planner_app.id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Planner item not found"
        )
    
    updated_item = update_planner_item(
        db=db,
        item_id=item_id,
        description=item_update.description,
        category=item_update.category,
        commit=False
    )
    record_family_event(db, family.id, current_user.id, "planner.updated", item_id, planner_app.id, "planner")
    db.commit()
    
    created_by = get_user_by_id(db, updated_item.created_by_id)
    last_completed_by_email = None
    if updated_item.last_completed_by_id:
        last_completed_by = get_user_by_id(db, updated_item.last_completed_by_id)
        last_completed_by_email = last_completed_by.email if last_completed_by else None
    
    return {
        "id": updated_item.id,
        "description": updated_item.description,
        "category": updated_item.category,
        "status": updated_item.status,
        "completionCount": updated_item.completion_count,
        "createdByEmail": created_by.email,
        "lastCompletedByEmail": last_completed_by_email,
        "lastCompletedAt": updated_item.last_completed_at,
        "createdAt": updated_item.created_at,
        "updatedAt": updated_item.updated_at
    }


@router.post("/{item_id}/complete", response_model=PlannerItemResponse, status_code=status.HTTP_200_OK)
def complete_item(
    item_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    family_info = Depends(get_current_family),
    planner_app = Depends(get_planner_app)
):
    """Mark a planner item as complete."""
    family = family_info["family"]
    db_item = get_planner_item(db, item_id)
    
    if not db_item or db_item.family_id != family.id or db_item.app_id != planner_app.id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Planner item not found"
        )
    
    completed_item = mark_planner_item_complete(db, item_id, current_user.id, commit=False)
    record_family_event(db, family.id, current_user.id, "planner.completed", item_id, planner_app.id, "planner")
    db.commit()
    
    created_by = get_user_by_id(db, completed_item.created_by_id)
    last_completed_by = get_user_by_id(db, completed_item.last_completed_by_id)
    
    return {
        "id": completed_item.id,
        "description": completed_item.description,
        "category": completed_item.category,
        "status": completed_item.status,
        "completionCount": completed_item.completion_count,
        "createdByEmail": created_by.email,
        "lastCompletedByEmail": last_completed_by.email if last_completed_by else None,
        "lastCompletedAt": completed_item.last_completed_at,
        "createdAt": completed_item.created_at,
        "updatedAt": completed_item.updated_at
    }


@router.post("/{item_id}/reset", response_model=PlannerItemResponse, status_code=status.HTTP_200_OK)
def reset_item(
    item_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    family_info = Depends(get_current_family),
    planner_app = Depends(get_planner_app)
):
    """Reset a completed planner item back to pending."""
    family = family_info["family"]
    db_item = get_planner_item(db, item_id)
    
    if not db_item or db_item.family_id != family.id or db_item.app_id != planner_app.id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Planner item not found"
        )
    
    reset_item_obj = reset_planner_item(db, item_id, commit=False)
    record_family_event(db, family.id, current_user.id, "planner.reset", item_id, planner_app.id, "planner")
    db.commit()
    
    created_by = get_user_by_id(db, reset_item_obj.created_by_id)
    last_completed_by_email = None
    if reset_item_obj.last_completed_by_id:
        last_completed_by = get_user_by_id(db, reset_item_obj.last_completed_by_id)
        last_completed_by_email = last_completed_by.email if last_completed_by else None
    
    return {
        "id": reset_item_obj.id,
        "description": reset_item_obj.description,
        "category": reset_item_obj.category,
        "status": reset_item_obj.status,
        "completionCount": reset_item_obj.completion_count,
        "createdByEmail": created_by.email,
        "lastCompletedByEmail": last_completed_by_email,
        "lastCompletedAt": reset_item_obj.last_completed_at,
        "createdAt": reset_item_obj.created_at,
        "updatedAt": reset_item_obj.updated_at
    }


@router.delete("/{item_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_item(
    item_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    family_info = Depends(get_current_family),
    planner_app = Depends(get_planner_app),
    owner = Depends(require_family_owner)
):
    """Delete a planner item."""
    family = family_info["family"]
    db_item = get_planner_item(db, item_id)
    
    if not db_item or db_item.family_id != family.id or db_item.app_id != planner_app.id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Planner item not found"
        )
    
    deleted = delete_planner_item(db, item_id, commit=False)
    
    if not deleted:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to delete planner item"
        )
    
    record_family_event(db, family.id, current_user.id, "planner.deleted", item_id, planner_app.id, "planner")
    db.commit()
    return None
