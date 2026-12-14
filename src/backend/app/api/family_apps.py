"""App catalog and family app instances."""
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field, field_validator, model_validator
from sqlalchemy.orm import Session

from app.database import get_db
from app.activity import record_family_event
from app.depends import accessible_apps, get_current_family, require_family_owner
from app.models import FamilyApp, FamilyAppAccess, FamilyMembership

router = APIRouter(tags=["family-apps"])
TEMPLATES = {
    "activity-planner": "Activity Planner",
    "sound-space": "Sound Space",
    "baby-sound-space": "Baby Sound Space",
}


class AppAccess(BaseModel):
    accessMode: Literal["all", "selected"] = "all"
    memberIds: list[str] = Field(default_factory=list)

    @model_validator(mode="after")
    def validate_selection(self):
        if self.accessMode == "all" and self.memberIds:
            raise ValueError("Selected members are only valid for selected access")
        if len(set(self.memberIds)) != len(self.memberIds):
            raise ValueError("Duplicate members are not allowed")
        return self


class AppCreate(AppAccess):
    template: str
    name: str = Field(min_length=1, max_length=100)

    @field_validator("name")
    @classmethod
    def name_not_blank(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Name must not be blank")
        return value


def app_response(app: FamilyApp, db: Session, owner: bool) -> dict:
    response = {
        "id": app.id, "template": app.template, "name": app.name,
        "legacySoundSettings": app.legacy_sound_settings,
    }
    if owner:
        response["accessMode"] = "all" if app.all_members else "selected"
        response["memberIds"] = [
            row[0] for row in db.query(FamilyAppAccess.membership_id)
            .filter(FamilyAppAccess.app_id == app.id).all()
        ]
    return response


def selected_memberships(data: AppAccess, family_id: str, db: Session) -> list[FamilyMembership]:
    memberships = db.query(FamilyMembership).filter(
        FamilyMembership.family_id == family_id,
        FamilyMembership.role == "member",
        FamilyMembership.id.in_(data.memberIds),
    ).all()
    if len(memberships) != len(data.memberIds):
        raise HTTPException(status_code=422, detail="Invalid family member selection")
    return memberships


def set_access(app: FamilyApp, data: AppAccess, memberships: list[FamilyMembership], db: Session):
    app.all_members = data.accessMode == "all"
    db.query(FamilyAppAccess).filter(FamilyAppAccess.app_id == app.id).delete()
    db.add_all([FamilyAppAccess(app_id=app.id, membership_id=m.id) for m in memberships])


@router.get("/family/members")
def list_members(auth_data: dict = Depends(require_family_owner), db: Session = Depends(get_db)):
    members = db.query(FamilyMembership).filter(
        FamilyMembership.family_id == auth_data["family"].id,
        FamilyMembership.role == "member",
    ).order_by(FamilyMembership.created_at, FamilyMembership.id).all()
    return [{"id": m.id, "email": m.user.email, "name": m.user.name} for m in members]


@router.get("/app-catalog")
def catalog(family_info: dict = Depends(get_current_family)):
    return [{"id": key, "name": name} for key, name in TEMPLATES.items()]


@router.get("/family/apps")
def list_apps(family_info: dict = Depends(get_current_family), db: Session = Depends(get_db)):
    membership = family_info["membership"]
    query = db.query(FamilyApp).filter(FamilyApp.family_id == family_info["family"].id)
    query = accessible_apps(query, membership, db)
    apps = query.order_by(FamilyApp.created_at, FamilyApp.id).all()
    return [app_response(app, db, membership.role == "owner") for app in apps]


@router.post("/family/apps", status_code=status.HTTP_201_CREATED)
def add_app(data: AppCreate, auth_data: dict = Depends(require_family_owner), db: Session = Depends(get_db)):
    if data.template not in TEMPLATES:
        raise HTTPException(status_code=404, detail="MiniApp template not found")
    memberships = selected_memberships(data, auth_data["family"].id, db)
    app = FamilyApp(family_id=auth_data["family"].id, template=data.template, name=data.name)
    db.add(app)
    db.flush()
    set_access(app, data, memberships, db)
    record_family_event(db, app.family_id, auth_data["user"].id, "app.added", app.id, app.id, "family")
    db.commit()
    db.refresh(app)
    return app_response(app, db, True)


@router.put("/family/apps/{app_id}/access")
def update_access(app_id: str, data: AppAccess, auth_data: dict = Depends(require_family_owner), db: Session = Depends(get_db)):
    app = db.query(FamilyApp).filter(
        FamilyApp.id == app_id,
        FamilyApp.family_id == auth_data["family"].id,
    ).with_for_update().first()
    if not app:
        raise HTTPException(status_code=404, detail="MiniApp not found")
    memberships = selected_memberships(data, auth_data["family"].id, db)
    set_access(app, data, memberships, db)
    record_family_event(db, app.family_id, auth_data["user"].id, "app.access", app.id, app.id, "family")
    db.commit()
    return app_response(app, db, True)
