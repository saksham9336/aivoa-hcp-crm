from typing import List, Optional
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from .. import models, schemas
from ..database import get_db

router = APIRouter(prefix="/api/hcps", tags=["hcps"])


@router.post("", response_model=schemas.HCPOut)
def create_hcp(payload: schemas.HCPCreate, db: Session = Depends(get_db)):
    hcp = models.HCP(**payload.model_dump())
    db.add(hcp)
    db.commit()
    db.refresh(hcp)
    return hcp


@router.get("", response_model=List[schemas.HCPOut])
def list_hcps(search: Optional[str] = None, db: Session = Depends(get_db)):
    """Powers the 'Search or select HCP...' autocomplete field in the form."""
    query = db.query(models.HCP)
    if search:
        query = query.filter(models.HCP.name.ilike(f"%{search}%"))
    return query.order_by(models.HCP.name).limit(20).all()
