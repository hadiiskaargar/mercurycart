from datetime import datetime
from pydantic import BaseModel, field_validator
from typing import List, Optional

class Product(BaseModel):
    source: str
    title: str
    price: Optional[float] = None
    currency: Optional[str] = None
    url: str
    images: List[str] = []
    rating: Optional[float] = None
    review_count: Optional[int] = None
    availability: Optional[str] = None
    seller: Optional[str] = None
    extracted_at: datetime

    @field_validator("url")
    @classmethod
    def ensure_http(cls, v: str) -> str:
        if v and v.startswith("//"):
            return "https:" + v
        return v
