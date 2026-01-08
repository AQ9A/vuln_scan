from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from app.database import get_db
from app.models import User, Workspace, Scope, WorkspaceMember, UserRole
from app.schemas import (
    WorkspaceCreate, WorkspaceResponse, ScopeCreate, ScopeResponse,
    WorkspaceMemberResponse
)
from app.dependencies import get_current_user, require_workspace_role

router = APIRouter()


@router.post("", response_model=WorkspaceResponse, status_code=status.HTTP_201_CREATED)
async def create_workspace(
    workspace_data: WorkspaceCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Create a new workspace."""
    workspace = Workspace(
        name=workspace_data.name,
        description=workspace_data.description,
        created_by=current_user.id
    )
    db.add(workspace)
    db.commit()
    db.refresh(workspace)
    
    # Add creator as owner
    member = WorkspaceMember(
        workspace_id=workspace.id,
        user_id=current_user.id,
        role=UserRole.OWNER
    )
    db.add(member)
    db.commit()
    
    db.refresh(workspace)
    return workspace


@router.get("", response_model=list[WorkspaceResponse])
async def list_workspaces(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """List all workspaces the user has access to."""
    workspaces = db.query(Workspace).join(WorkspaceMember).filter(
        WorkspaceMember.user_id == current_user.id
    ).all()
    return workspaces


@router.get("/{workspace_id}", response_model=WorkspaceResponse)
async def get_workspace(
    workspace_id: int,
    workspace: Workspace = Depends(require_workspace_role(UserRole.VIEWER)),
    db: Session = Depends(get_db)
):
    """Get workspace details."""
    return workspace


@router.post("/{workspace_id}/scopes", response_model=ScopeResponse, status_code=status.HTTP_201_CREATED)
async def add_scope(
    workspace_id: int,
    scope_data: ScopeCreate,
    workspace: Workspace = Depends(require_workspace_role(UserRole.ADMIN)),
    db: Session = Depends(get_db)
):
    """Add a scope rule to workspace."""
    scope = Scope(
        workspace_id=workspace_id,
        domain_pattern=scope_data.domain_pattern,
        cidr_block=scope_data.cidr_block,
        allow_private_ips=scope_data.allow_private_ips
    )
    db.add(scope)
    db.commit()
    db.refresh(scope)
    return scope


@router.get("/{workspace_id}/scopes", response_model=list[ScopeResponse])
async def list_scopes(
    workspace_id: int,
    workspace: Workspace = Depends(require_workspace_role(UserRole.VIEWER)),
    db: Session = Depends(get_db)
):
    """List all scope rules for workspace."""
    scopes = db.query(Scope).filter(Scope.workspace_id == workspace_id).all()
    return scopes


@router.delete("/{workspace_id}/scopes/{scope_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_scope(
    workspace_id: int,
    scope_id: int,
    workspace: Workspace = Depends(require_workspace_role(UserRole.ADMIN)),
    db: Session = Depends(get_db)
):
    """Delete a scope rule."""
    scope = db.query(Scope).filter(
        Scope.id == scope_id,
        Scope.workspace_id == workspace_id
    ).first()
    
    if not scope:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Scope not found"
        )
    
    db.delete(scope)
    db.commit()
    return None

