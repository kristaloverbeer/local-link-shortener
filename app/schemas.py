from pydantic import BaseModel, HttpUrl

class InputUrl(BaseModel):
    url: HttpUrl
