from pydantic import BaseModel


class LoginRequest(BaseModel):
    username: str
    password: str


class WebsiteCreate(BaseModel):
    name: str
    domain: str


class WebsiteOut(BaseModel):
    id: str
    name: str
    domain: str
    created_at: str

    class Config:
        from_attributes = True
