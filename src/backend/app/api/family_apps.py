"""App catalog and family app instances."""
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field, field_validator
from sqlalchemy.orm import Session

from app.database import get_db
from app.depends import get_current_family, require_family_owner
from app.models import FamilyApp

router = APIRouter(tags=["family-apps"])
TEMPLATES = {
    "activity-planner": "Activity Planner",
    "sound-space": "Sound Space",
}


class AppCreate(BaseModel):
    template: str
    name: str = Field(min_length=1, max_length=100)

    @field_validator("name")
    @classmethod
    def name_not_blank(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Name must not be blank")
        return value


def app_response(app: FamilyApp) -> dict:
    return {
        "id": app.id, "template": app.template, "name": app.name,
        "legacySoundSettings": app.legacy_sound_settings,
    }


@router.get("/app-catalog")
def catalog(family_info: dict = Depends(get_current_family)):
    return [{"id": key, "name": name} for key, name in TEMPLATES.items()]


@router.get("/family/apps")
def list_apps(family_info: dict = Depends(get_current_family), db: Session = Depends(get_db)):
    apps = db.query(FamilyApp).filter(FamilyApp.family_id == family_info["family"].id).order_by(
        FamilyApp.created_at, FamilyApp.id
    ).all()
    return [app_response(app) for app in apps]


@router.post("/family/apps", status_code=status.HTTP_201_CREATED)
def add_app(data: AppCreate, auth_data: dict = Depends(require_family_owner), db: Session = Depends(get_db)):
    if data.template not in TEMPLATES:
        raise HTTPException(status_code=404, detail="App template not found")
    app = FamilyApp(family_id=auth_data["family"].id, template=data.template, name=data.name)
    db.add(app)
    db.commit()
    db.refresh(app)
    return app_response(app)
