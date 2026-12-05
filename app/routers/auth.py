from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.core.security import verify_password, get_password_hash, create_access_token, create_refresh_token
from app.core.deps import get_current_user
from app.models.entities import User, Organization, Role, Site
from app.models.enums import RoleName
from app.schemas.all_schemas import (
    UserLogin, TokenResponse, UserCreate, UserResponse, OrganizationCreate, OrganizationResponse,
    SiteCreate, SiteResponse
)
from app.services.audit_service import AuditService

router = APIRouter(prefix="/auth", tags=["Authentication & Organization"])

@router.post("/register-organization", response_model=OrganizationResponse)
def register_organization(data: OrganizationCreate, db: Session = Depends(get_db)):
    existing = db.query(Organization).filter((Organization.name == data.name) | (Organization.slug == data.slug)).first()
    if existing:
        raise HTTPException(status_code=400, detail="Organization with this name or slug already exists.")

    org = Organization(name=data.name, slug=data.slug, description=data.description)
    db.add(org)
    db.flush()

    # Ensure system roles exist
    for r_name in RoleName:
        r = db.query(Role).filter(Role.name == r_name.value).first()
        if not r:
            r = Role(name=r_name.value, description=f"Standard role for {r_name.value}")
            db.add(r)
            db.flush()

    admin_role = db.query(Role).filter(Role.name == RoleName.ORG_ADMIN.value).first()
    user = User(
        organization_id=org.id,
        email=data.admin_email,
        hashed_password=get_password_hash(data.admin_password),
        full_name=data.admin_name,
        title="Administrator"
    )
    user.roles.append(admin_role)
    db.add(user)
    db.flush()

    AuditService.record_event(
        db=db,
        organization_id=org.id,
        actor_id=user.id,
        action="REGISTER_ORGANIZATION",
        record_type="ORGANIZATION",
        record_id=org.id
    )

    db.commit()
    db.refresh(org)
    return org

@router.post("/login", response_model=TokenResponse)
def login(data: UserLogin, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == data.email).first()
    if not user or not verify_password(data.password, user.hashed_password):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid email or password")
    if not user.is_active:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="User account is inactive")

    roles = [r.name for r in user.roles]
    access_token = create_access_token(user.id, extra_claims={"org_id": user.organization_id, "roles": roles})
    refresh_token = create_refresh_token(user.id)

    AuditService.record_event(
        db=db,
        organization_id=user.organization_id,
        actor_id=user.id,
        action="USER_LOGIN",
        record_type="USER",
        record_id=user.id
    )
    db.commit()

    return TokenResponse(
        access_token=access_token,
        refresh_token=refresh_token,
        user_id=user.id,
        organization_id=user.organization_id,
        roles=roles
    )

@router.post("/users", response_model=UserResponse)
def create_user(data: UserCreate, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    existing = db.query(User).filter(User.organization_id == current_user.organization_id, User.email == data.email).first()
    if existing:
        raise HTTPException(status_code=400, detail="User already exists in this organization")

    user = User(
        organization_id=current_user.organization_id,
        email=data.email,
        hashed_password=get_password_hash(data.password),
        full_name=data.full_name,
        title=data.title,
        department=data.department
    )
    for r_name in data.role_names:
        role = db.query(Role).filter(Role.name == r_name).first()
        if role:
            user.roles.append(role)
    db.add(user)
    db.commit()
    db.refresh(user)
    return UserResponse(
        id=user.id,
        organization_id=user.organization_id,
        email=user.email,
        full_name=user.full_name,
        title=user.title,
        department=user.department,
        is_active=user.is_active,
        roles=[r.name for r in user.roles],
        created_at=user.created_at
    )

@router.get("/users/me", response_model=UserResponse)
def get_me(current_user: User = Depends(get_current_user)):
    return UserResponse(
        id=current_user.id,
        organization_id=current_user.organization_id,
        email=current_user.email,
        full_name=current_user.full_name,
        title=current_user.title,
        department=current_user.department,
        is_active=current_user.is_active,
        roles=[r.name for r in current_user.roles],
        created_at=current_user.created_at
    )

@router.post("/sites", response_model=SiteResponse)
def create_site(data: SiteCreate, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    site = Site(
        organization_id=current_user.organization_id,
        name=data.name,
        code=data.code,
        location=data.location,
        description=data.description
    )
    db.add(site)
    db.commit()
    db.refresh(site)
    return site
