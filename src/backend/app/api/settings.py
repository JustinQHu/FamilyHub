"""Family settings and individual account preferences."""
from typing import Literal
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from fastapi import APIRouter, Depends
from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator
from sqlalchemy.orm import Session

from app.activity import record_family_event
from app.database import get_db
from app.depends import get_current_family, get_current_user, require_family_owner
from app.models import FamilySettings, User, UserPreferences

router = APIRouter(tags=["settings"])


class FamilySettingsUpdate(BaseModel):
    name: str = Field(min_length=1, max_length=255)
    timezone: str = Field(min_length=1, max_length=100)

    @field_validator("name")
    @classmethod
    def valid_name(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Family name must not be blank")
        return value

    @field_validator("timezone")
    @classmethod
    def valid_timezone(cls, value: str) -> str:
        try:
            ZoneInfo(value)
        except (ZoneInfoNotFoundError, ValueError):
            raise ValueError("Invalid IANA timezone")
        return value


class PreferencesUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    locale: Literal["en", "zh"] | None = None
    theme: Literal["light", "dark"] | None = None
    familyNotifications: bool | None = None
    plannerNotifications: bool | None = None

    @model_validator(mode="after")
    def validate_changes(self):
        if not self.model_fields_set or any(getattr(self, field) is None for field in self.model_fields_set):
            raise ValueError("Provide non-null preferences to update")
        return self


def preferences_response(preferences: UserPreferences | None) -> dict:
    return {
        "locale": preferences.locale if preferences else None,
        "theme": preferences.theme if preferences else None,
        "familyNotifications": preferences.family_notifications if preferences else True,
        "plannerNotifications": preferences.planner_notifications if preferences else True,
    }


@router.get("/settings/user")
def get_preferences(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return preferences_response(db.get(UserPreferences, user.id))


@router.put("/settings/user")
def update_preferences(data: PreferencesUpdate, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    preferences = db.get(UserPreferences, user.id)
    if not preferences:
        preferences = UserPreferences(user_id=user.id, family_notifications=True, planner_notifications=True)
        db.add(preferences)
    names = {"familyNotifications": "family_notifications", "plannerNotifications": "planner_notifications"}
    for field in data.model_fields_set:
        setattr(preferences, names.get(field, field), getattr(data, field))
    db.commit()
    return preferences_response(preferences)


@router.get("/family/settings")
def get_family_settings(family_info: dict = Depends(get_current_family), db: Session = Depends(get_db)):
    family = family_info["family"]
    settings = db.get(FamilySettings, family.id)
    return {"name": family.name, "timezone": settings.timezone if settings else "UTC"}


@router.put("/family/settings")
def update_family_settings(data: FamilySettingsUpdate, auth: dict = Depends(require_family_owner), db: Session = Depends(get_db)):
    family = auth["family"]
    settings = db.get(FamilySettings, family.id)
    old_timezone = settings.timezone if settings else "UTC"
    if data.name != family.name or data.timezone != old_timezone:
        family.name = data.name
        if settings:
            settings.timezone = data.timezone
        else:
            db.add(FamilySettings(family_id=family.id, timezone=data.timezone))
        record_family_event(db, family.id, auth["user"].id, "family.settings", family.id, notification_kind="family")
        db.commit()
    return {"name": family.name, "timezone": data.timezone}
