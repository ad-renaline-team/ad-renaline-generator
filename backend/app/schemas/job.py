from pydantic import BaseModel


class Job(BaseModel):
    prompt: str
    style: str | None
    lang: str | None
    languages: list[str] | None = None
