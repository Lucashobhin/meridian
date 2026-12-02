from alembic import context

from app.core.config import settings
from app.core.database import Base, engine
from app.modules.auth.models import User  # noqa: F401

# Meridian slice 1 model registration
from app.modules.schools import models as school_models
from app.modules.catalog import models as catalog_models
from app.modules.audit import models as audit_models

# Meridian slice 2 model registration
from app.modules.agreements import models as agreement_models
from app.modules.onboarding import models as onboarding_models
from app.modules.compliance import models as compliance_models
from app.modules.engagement import models as engagement_models
from app.core import idempotency

from app.modules.service_requests import models as service_request_models

from app.modules.package_offerings import models as package_offering_models

from app.modules.discovery import models as discovery_models

from app.modules.establishment import models as establishment_models

from app.modules.invitations import models as invitation_models

target_metadata = Base.metadata


if context.is_offline_mode():
    context.configure(
        url=settings.database_url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
    )
    with context.begin_transaction():
        context.run_migrations()
else:
    with engine.connect() as connection:
        context.configure(
            connection=connection,
            target_metadata=target_metadata,
        )
        with context.begin_transaction():
            context.run_migrations()
