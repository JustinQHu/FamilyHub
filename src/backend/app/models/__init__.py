from sqlalchemy import Column, String, Integer, DateTime, Text, Boolean, ForeignKey, Enum, UniqueConstraint, true
from sqlalchemy.orm import relationship
from datetime import datetime
import uuid

from app.database import Base


class User(Base):
    __tablename__ = "users"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    email = Column(String(255), unique=True, nullable=False, index=True)
    password_hash = Column(String(255), nullable=True)
    name = Column(String(100), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    # Relationships
    families = relationship("FamilyMembership", back_populates="user")
    sessions = relationship("FamilySession", back_populates="user")


class Family(Base):
    __tablename__ = "families"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    name = Column(String(255), nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    # Relationships
    members = relationship("FamilyMembership", back_populates="family", cascade="all, delete-orphan")
    appliances = relationship("FamilyAppliance", back_populates="family", cascade="all, delete-orphan")
    planner = relationship("FamilyPlanner", back_populates="family", uselist=False, cascade="all, delete-orphan")
    invitations = relationship("FamilyInvitation", back_populates="family", cascade="all, delete-orphan")
    planner_items = relationship("PlannerItem", back_populates="family", cascade="all, delete-orphan")


class FamilyMembership(Base):
    __tablename__ = "family_memberships"
    __table_args__ = (
        UniqueConstraint('family_id', 'user_id', name='unique_family_user'),
    )

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    family_id = Column(String(36), ForeignKey("families.id"), nullable=False)
    user_id = Column(String(36), ForeignKey("users.id"), nullable=False)
    role = Column(String(20), nullable=False)  # "owner" or "member"
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    # Relationships
    family = relationship("Family", back_populates="members")
    user = relationship("User", back_populates="families")


class FamilyInvitation(Base):
    __tablename__ = "family_invitations"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    family_id = Column(String(36), ForeignKey("families.id"), nullable=False)
    email = Column(String(255), nullable=False)
    invited_by_id = Column(String(36), ForeignKey("users.id"), nullable=False)
    status = Column(String(20), nullable=False, default="pending")  # "pending", "accepted", "declined"
    expires_at = Column(DateTime, nullable=False)
    accepted_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    # Relationships
    family = relationship("Family", back_populates="invitations")
    invited_by = relationship("User")



class FamilySession(Base):
    __tablename__ = "family_sessions"

    token_hash = Column(String(64), primary_key=True)
    user_id = Column(String(36), ForeignKey("users.id"), nullable=False)
    active_family_id = Column(String(36), ForeignKey("families.id"), nullable=True)
    expires_at = Column(DateTime, nullable=False)
    is_revoked = Column(Boolean, default=False, nullable=False)
    token = Column(String(64), unique=True, nullable=False)  # Unhashed token for retrieval
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    # Relationships
    user = relationship("User", back_populates="sessions")


class EmailToken(Base):
    __tablename__ = "email_tokens"

    token_hash = Column(String(64), primary_key=True)
    email = Column(String(255), nullable=False)
    family_id = Column(String(36), ForeignKey("families.id"), nullable=True)
    expires_at = Column(DateTime, nullable=False)
    is_used = Column(Boolean, default=False, nullable=False)
    token = Column(String(64), unique=True, nullable=False)  # Unhashed token for sending in email
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)


class EmailCode(Base):
    """Short one-time code emailed during sign-in or registration."""
    __tablename__ = "email_codes"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    email = Column(String(255), nullable=False, index=True)
    code_hash = Column(String(64), nullable=False)
    expires_at = Column(DateTime, nullable=False)
    attempts = Column(Integer, default=0, nullable=False)
    is_used = Column(Boolean, default=False, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)


class FamilyPlanner(Base):
    __tablename__ = "family_planners"

    family_id = Column(String(36), ForeignKey("families.id"), primary_key=True)
    state_json = Column(Text, nullable=False)  # JSON string of planner state
    revision = Column(Integer, default=0, nullable=False)  # For conflict detection
    updated_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    # Relationships
    family = relationship("Family", back_populates="planner")


class Appliance(Base):
    __tablename__ = "appliances"

    id = Column(String(36), primary_key=True)
    name = Column(String(255), nullable=False, unique=True)
    description = Column(Text, nullable=False)
    icon = Column(String(10), nullable=False)
    category = Column(String(50), nullable=False)
    enabled_by_default = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    # Relationships
    families = relationship("FamilyAppliance", back_populates="appliance")


class FamilyAppliance(Base):
    __tablename__ = "family_appliances"
    __table_args__ = (
        UniqueConstraint('family_id', 'appliance_id', name='unique_family_appliance'),
    )

    id = Column(Integer, primary_key=True, autoincrement=True)
    family_id = Column(String(36), ForeignKey("families.id"), nullable=False)
    appliance_id = Column(String(36), ForeignKey("appliances.id"), nullable=False)
    enabled = Column(Boolean, default=True, nullable=False)
    enabled_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    # Relationships
    family = relationship("Family", back_populates="appliances")
    appliance = relationship("Appliance", back_populates="families")


class FamilyApp(Base):
    __tablename__ = "family_apps"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    family_id = Column(String(36), ForeignKey("families.id"), nullable=False, index=True)
    template = Column(String(30), nullable=False)
    name = Column(String(100), nullable=False)
    legacy_sound_settings = Column(Boolean, nullable=False, default=False)
    all_members = Column(Boolean, nullable=False, default=True, server_default=true())
    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)


class FamilyAppAccess(Base):
    __tablename__ = "family_app_access"

    app_id = Column(String(36), ForeignKey("family_apps.id", ondelete="CASCADE"), primary_key=True)
    membership_id = Column(String(36), ForeignKey("family_memberships.id", ondelete="CASCADE"), primary_key=True)


class FamilySettings(Base):
    __tablename__ = "family_settings"

    family_id = Column(String(36), ForeignKey("families.id"), primary_key=True)
    timezone = Column(String(100), nullable=False, default="UTC")


class UserPreferences(Base):
    __tablename__ = "user_preferences"

    user_id = Column(String(36), ForeignKey("users.id"), primary_key=True)
    locale = Column(String(10), nullable=True)
    theme = Column(String(10), nullable=True)
    family_notifications = Column(Boolean, nullable=False, default=True)
    planner_notifications = Column(Boolean, nullable=False, default=True)


class FamilyAuditLog(Base):
    __tablename__ = "family_audit_logs"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    family_id = Column(String(36), ForeignKey("families.id"), nullable=False, index=True)
    actor_id = Column(String(36), ForeignKey("users.id"), nullable=False)
    app_id = Column(String(36), ForeignKey("family_apps.id"), nullable=True)
    action = Column(String(40), nullable=False)
    resource_id = Column(String(36), nullable=True)
    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)


class Notification(Base):
    __tablename__ = "notifications"
    __table_args__ = (UniqueConstraint("event_id", "user_id", name="unique_notification_event_user"),)

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    event_id = Column(String(36), ForeignKey("family_audit_logs.id"), nullable=False)
    user_id = Column(String(36), ForeignKey("users.id"), nullable=False, index=True)
    read_at = Column(DateTime, nullable=True)


class PlannerItem(Base):
    __tablename__ = "planner_items"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    family_id = Column(String(36), ForeignKey("families.id"), nullable=False)
    app_id = Column(String(36), ForeignKey("family_apps.id"), nullable=False, index=True)
    description = Column(String(255), nullable=False)
    category = Column(String(50), nullable=True)  # Optional category for grouping
    status = Column(String(20), nullable=False, default="pending")  # "pending" or "completed"
    completion_count = Column(Integer, default=0, nullable=False)
    created_by_id = Column(String(36), ForeignKey("users.id"), nullable=False)
    last_completed_at = Column(DateTime, nullable=True)
    last_completed_by_id = Column(String(36), ForeignKey("users.id"), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    # Relationships
    family = relationship("Family", foreign_keys=[family_id])
    created_by = relationship("User", foreign_keys=[created_by_id])
    last_completed_by = relationship("User", foreign_keys=[last_completed_by_id])
    completions = relationship("PlannerItemCompletion", back_populates="item", cascade="all, delete-orphan")


class PlannerItemCompletion(Base):
    __tablename__ = "planner_item_completions"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    item_id = Column(String(36), ForeignKey("planner_items.id"), nullable=False)
    completed_by_id = Column(String(36), ForeignKey("users.id"), nullable=False)
    completed_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    # Relationships
    item = relationship("PlannerItem", back_populates="completions")
    completed_by = relationship("User")
