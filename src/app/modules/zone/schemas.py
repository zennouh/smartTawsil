from pydantic import BaseModel, ConfigDict, Field


class ZoneCreate(BaseModel):
    name: str = Field(min_length=5)
    code_postal: int
    
    
    
class ZoneUpdate(BaseModel):
    name: str | None = None
    code_postal: int | None = None    
    
    
class ZoneResponse(BaseModel):
    name: str | None = None
    code_postal: int | None = None    
    model_config = ConfigDict(from_attributes=True)        