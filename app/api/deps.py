import uuid

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jose import JWTError, jwt
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.database import get_db
from app.models.business import Business

security = HTTPBearer()


async def get_current_business(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: AsyncSession = Depends(get_db),
) -> Business:
    try:
        payload = jwt.decode(
            credentials.credentials, settings.secret_key, algorithms=[settings.algorithm]
        )
        business_id = payload.get("business_id")
        if not business_id:
            raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid token")
    except JWTError:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid token")

    result = await db.execute(
        select(Business).where(
            Business.id == uuid.UUID(business_id),
            Business.is_active == True,
        )
    )
    business = result.scalars().first()
    if not business:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Business not found")
    return business
