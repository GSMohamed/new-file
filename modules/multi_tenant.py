"""
Multi-tenant Architecture Module
Provides organization management, team structure, and resource isolation
"""
import os
import uuid
import hashlib
from datetime import datetime
from typing import Dict, List, Optional, Any, Set
from dataclasses import dataclass, field
from sqlalchemy import Column, String, Integer, Boolean, DateTime, Text, ForeignKey, JSON
from sqlalchemy.orm import relationship
from modules.database import Base, SessionLocal
from modules.security import encryption


@dataclass
class TenantConfig:
    """Tenant-specific configuration."""
    max_users: int = 100
    max_storage_gb: int = 100
    max_datasets: int = 1000
    allowed_features: List[str] = field(default_factory=lambda: ['basic', 'analytics'])
    custom_branding: Dict[str, str] = field(default_factory=dict)
    api_rate_limit: int = 1000  # requests per hour
    data_retention_days: int = 365


class Organization(Base):
    """Organization (Tenant) model."""
    __tablename__ = 'organizations'
    
    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    name = Column(String(255), nullable=False)
    slug = Column(String(100), unique=True, nullable=False)  # URL-friendly name
    plan = Column(String(50), default='basic')  # basic, pro, enterprise
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Configuration
    config = Column(JSON, default={})
    settings = Column(JSON, default={})
    
    # Branding
    logo_url = Column(String(500))
    primary_color = Column(String(7), default='#4ade80')
    custom_domain = Column(String(255))
    
    # Relationships
    users = relationship("OrganizationUser", back_populates="organization")
    teams = relationship("Team", back_populates="organization")
    
    def get_config(self) -> TenantConfig:
        """Get tenant configuration."""
        config_dict = self.config or {}
        return TenantConfig(**config_dict)
    
    def is_feature_allowed(self, feature: str) -> bool:
        """Check if feature is allowed for this tenant."""
        config = self.get_config()
        return feature in config.allowed_features
    
    def has_capacity(self, resource_type: str) -> bool:
        """Check if tenant has capacity for new resource."""
        config = self.get_config()
        
        if resource_type == 'user':
            return len(self.users) < config.max_users
        elif resource_type == 'dataset':
            # Would query actual dataset count
            return True
        
        return True


class OrganizationUser(Base):
    """User within an organization with role."""
    __tablename__ = 'organization_users'
    
    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    organization_id = Column(String(36), ForeignKey('organizations.id'), nullable=False)
    user_id = Column(Integer, ForeignKey('users.id'), nullable=False)
    role = Column(String(50), default='member')  # owner, admin, member, viewer
    joined_at = Column(DateTime, default=datetime.utcnow)
    is_active = Column(Boolean, default=True)
    
    # Team memberships
    team_ids = Column(JSON, default=[])
    
    # Permissions override
    permissions = Column(JSON, default={})
    
    organization = relationship("Organization", back_populates="users")


class Team(Base):
    """Team within an organization."""
    __tablename__ = 'teams'
    
    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    organization_id = Column(String(36), ForeignKey('organizations.id'), nullable=False)
    name = Column(String(100), nullable=False)
    description = Column(Text)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Team settings
    settings = Column(JSON, default={})
    
    organization = relationship("Organization", back_populates="teams")


class TenantManager:
    """Manage multi-tenant operations."""
    
    def __init__(self):
        self._tenant_context: Optional[str] = None
    
    def create_organization(self, name: str, slug: str, plan: str = 'basic',
                         owner_email: str = None) -> Organization:
        """Create a new organization/tenant."""
        session = SessionLocal()
        try:
            # Check if slug exists
            existing = session.query(Organization).filter_by(slug=slug).first()
            if existing:
                raise ValueError(f"Organization with slug '{slug}' already exists")
            
            # Create organization
            org = Organization(
                name=name,
                slug=slug,
                plan=plan,
                config=self._get_default_config(plan)
            )
            
            session.add(org)
            session.flush()  # Get org ID
            
            # Create owner user if email provided
            if owner_email:
                # Would create user and link to org
                pass
            
            session.commit()
            return org
            
        except Exception as e:
            session.rollback()
            raise e
        finally:
            session.close()
    
    def _get_default_config(self, plan: str) -> Dict:
        """Get default configuration for plan."""
        configs = {
            'basic': {
                'max_users': 5,
                'max_storage_gb': 10,
                'max_datasets': 50,
                'allowed_features': ['basic', 'analytics', 'dashboards'],
                'api_rate_limit': 100
            },
            'pro': {
                'max_users': 25,
                'max_storage_gb': 100,
                'max_datasets': 500,
                'allowed_features': ['basic', 'analytics', 'dashboards', 'ai', 'api', 'exports'],
                'api_rate_limit': 1000
            },
            'enterprise': {
                'max_users': 1000,
                'max_storage_gb': 1000,
                'max_datasets': 10000,
                'allowed_features': ['basic', 'analytics', 'dashboards', 'ai', 'api', 'exports', 'advanced_security', 'sla', 'dedicated_support'],
                'api_rate_limit': 10000
            }
        }
        return configs.get(plan, configs['basic'])
    
    def get_organization(self, org_id: Optional[str] = None,
                        slug: Optional[str] = None) -> Optional[Organization]:
        """Get organization by ID or slug."""
        session = SessionLocal()
        try:
            if org_id:
                return session.query(Organization).filter_by(id=org_id).first()
            elif slug:
                return session.query(Organization).filter_by(slug=slug).first()
            return None
        finally:
            session.close()
    
    def list_organizations(self, user_id: Optional[int] = None) -> List[Organization]:
        """List organizations (optionally filtered by user membership)."""
        session = SessionLocal()
        try:
            if user_id:
                # Get orgs where user is member
                memberships = session.query(OrganizationUser).filter_by(user_id=user_id).all()
                org_ids = [m.organization_id for m in memberships]
                return session.query(Organization).filter(Organization.id.in_(org_ids)).all()
            else:
                return session.query(Organization).all()
        finally:
            session.close()
    
    def add_user_to_organization(self, org_id: str, user_id: int,
                                 role: str = 'member') -> OrganizationUser:
        """Add user to organization."""
        session = SessionLocal()
        try:
            org = session.query(Organization).filter_by(id=org_id).first()
            if not org:
                raise ValueError("Organization not found")
            
            # Check capacity
            if not org.has_capacity('user'):
                raise ValueError("Organization user limit reached")
            
            # Check if already member
            existing = session.query(OrganizationUser).filter_by(
                organization_id=org_id,
                user_id=user_id
            ).first()
            
            if existing:
                raise ValueError("User already in organization")
            
            membership = OrganizationUser(
                organization_id=org_id,
                user_id=user_id,
                role=role
            )
            
            session.add(membership)
            session.commit()
            return membership
            
        except Exception as e:
            session.rollback()
            raise e
        finally:
            session.close()
    
    def create_team(self, org_id: str, name: str, 
                   description: str = None) -> Team:
        """Create a team within organization."""
        session = SessionLocal()
        try:
            team = Team(
                organization_id=org_id,
                name=name,
                description=description
            )
            
            session.add(team)
            session.commit()
            return team
            
        except Exception as e:
            session.rollback()
            raise e
        finally:
            session.close()
    
    def get_user_role_in_org(self, org_id: str, user_id: int) -> Optional[str]:
        """Get user's role in organization."""
        session = SessionLocal()
        try:
            membership = session.query(OrganizationUser).filter_by(
                organization_id=org_id,
                user_id=user_id
            ).first()
            
            return membership.role if membership else None
        finally:
            session.close()
    
    def has_permission(self, org_id: str, user_id: int, 
                      permission: str) -> bool:
        """Check if user has specific permission in organization."""
        role = self.get_user_role_in_org(org_id, user_id)
        
        if not role:
            return False
        
        # Role-based permissions
        role_permissions = {
            'owner': ['all'],
            'admin': ['read', 'write', 'delete', 'manage_users', 'manage_settings'],
            'member': ['read', 'write'],
            'viewer': ['read']
        }
        
        user_permissions = role_permissions.get(role, [])
        return 'all' in user_permissions or permission in user_permissions


class ResourceIsolator:
    """Ensure resource isolation between tenants."""
    
    @staticmethod
    def apply_tenant_filter(query, org_id: str, user_id: Optional[int] = None):
        """Apply tenant filtering to database query."""
        # This would modify SQLAlchemy query to include org_id filter
        return query.filter_by(organization_id=org_id)
    
    @staticmethod
    def generate_tenant_path(org_id: str, resource_type: str) -> str:
        """Generate isolated storage path for tenant."""
        # Create hash-based path for security
        org_hash = hashlib.md5(org_id.encode()).hexdigest()[:8]
        return f"tenants/{org_hash}/{resource_type}"
    
    @staticmethod
    def validate_resource_access(resource_org_id: str, 
                                requesting_org_id: str) -> bool:
        """Validate cross-tenant resource access."""
        return resource_org_id == requesting_org_id


class TenantMiddleware:
    """Middleware for handling tenant context in requests."""
    
    def __init__(self):
        self.tenant_manager = TenantManager()
        self.current_tenant: Optional[str] = None
    
    def set_tenant_context(self, org_id: str):
        """Set current tenant context."""
        self.current_tenant = org_id
        # Store in thread-local or context variable
        os.environ['DDE_CURRENT_TENANT'] = org_id
    
    def get_tenant_context(self) -> Optional[str]:
        """Get current tenant context."""
        return os.environ.get('DDE_CURRENT_TENANT')
    
    def clear_tenant_context(self):
        """Clear tenant context."""
        self.current_tenant = None
        os.environ.pop('DDE_CURRENT_TENANT', None)
    
    def resolve_tenant_from_request(self, request_headers: Dict) -> Optional[str]:
        """Resolve tenant from HTTP request."""
        # Check custom header
        org_id = request_headers.get('X-Organization-ID')
        if org_id:
            return org_id
        
        # Check subdomain
        host = request_headers.get('Host', '')
        if '.' in host:
            subdomain = host.split('.')[0]
            org = self.tenant_manager.get_organization(slug=subdomain)
            if org:
                return org.id
        
        return None


class BillingTracker:
    """Track resource usage for billing purposes."""
    
    def __init__(self):
        self.usage_cache: Dict[str, Dict] = {}
    
    def record_usage(self, org_id: str, resource_type: str, 
                    amount: float, unit: str):
        """Record resource usage."""
        if org_id not in self.usage_cache:
            self.usage_cache[org_id] = {}
        
        if resource_type not in self.usage_cache[org_id]:
            self.usage_cache[org_id][resource_type] = {
                'amount': 0,
                'unit': unit,
                'last_updated': datetime.now()
            }
        
        self.usage_cache[org_id][resource_type]['amount'] += amount
        self.usage_cache[org_id][resource_type]['last_updated'] = datetime.now()
    
    def get_usage(self, org_id: str, resource_type: Optional[str] = None) -> Dict:
        """Get usage for organization."""
        org_usage = self.usage_cache.get(org_id, {})
        
        if resource_type:
            return org_usage.get(resource_type, {})
        
        return org_usage
    
    def check_quota(self, org_id: str, resource_type: str) -> bool:
        """Check if organization is within quota."""
        org = TenantManager().get_organization(org_id)
        if not org:
            return False
        
        config = org.get_config()
        current_usage = self.get_usage(org_id, resource_type)
        
        if resource_type == 'storage':
            max_gb = config.max_storage_gb
            current_gb = current_usage.get('amount', 0)
            return current_gb < max_gb
        
        return True


# Global instances
tenant_manager = TenantManager()
tenant_middleware = TenantMiddleware()
resource_isolator = ResourceIsolator()
billing_tracker = BillingTracker()
