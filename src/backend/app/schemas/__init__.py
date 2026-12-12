from pydantic import BaseModel, EmailStr, Field
from datetime import datetime
from typing import Optional, List


# Auth Schemas
class EmailRequest(BaseModel):
    email: EmailStr


class VerifyCodeRequest(BaseModel):
    email: EmailStr
    code: str = Field(pattern=r"^\d{6}$")


class RegisterRequest(VerifyCodeRequest):
    name: str = Field(min_length=1, max_length=100)
    password: str = Field(min_length=8, max_length=72)  # bcrypt ignores/rejects >72 bytes


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=72)


class AccountInfo(BaseModel):
    email: str
    activeFamily: Optional["FamilyInfo"] = None


class FamilyInfo(BaseModel):
    id: str
    name: str
    role: str  # "owner" or "member"

    class Config:
        from_attributes = True


class AccountResponse(BaseModel):
    authenticated: bool
    account: Optional[AccountInfo] = None


# Account Schemas
class FamilyCreate(BaseModel):
    name: str


class FamilyResponse(BaseModel):
    id: str
    name: str
    role: str
    createdAt: datetime

    class Config:
        from_attributes = True


# Planner Schemas
class PlannerState(BaseModel):
    pendingItems: List[dict] = []
    completedItems: List[dict] = []
    selectedItem: Optional[str] = None
    expectedUpdatedAt: Optional[str] = None
    updatedAt: Optional[str] = None


class PlannerResponse(BaseModel):
    state: PlannerState
    revision: Optional[str] = None

    class Config:
        from_attributes = True


class PlannerUpdate(BaseModel):
    state: PlannerState


# Planner Items Schemas
class PlannerItemBase(BaseModel):
    description: str
    category: Optional[str] = None


class PlannerItemCreate(PlannerItemBase):
    pass


class PlannerItemUpdate(BaseModel):
    description: Optional[str] = None
    category: Optional[str] = None


class PlannerItemResponse(PlannerItemBase):
    id: str
    status: str  # "pending" or "completed"
    completionCount: int
    createdByEmail: str
    lastCompletedByEmail: Optional[str] = None
    lastCompletedAt: Optional[datetime] = None
    createdAt: datetime
    updatedAt: datetime

    class Config:
        from_attributes = True


class PlannerItemCompletion(BaseModel):
    completedByEmail: str
    completedAt: datetime

    class Config:
        from_attributes = True


class PlannerItemDetailResponse(PlannerItemResponse):
    completions: Optional[List[PlannerItemCompletion]] = []


# Appliance Schemas
class ApplianceBase(BaseModel):
    id: str
    name: str
    description: str
    icon: str
    category: str
    enabled: bool


class ApplianceResponse(ApplianceBase):
    class Config:
        from_attributes = True


class ApplianceToggle(BaseModel):
    enabled: bool


# Error Schemas
class ErrorResponse(BaseModel):
    error: str
    detail: Optional[str] = None
