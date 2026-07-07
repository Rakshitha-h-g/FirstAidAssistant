from typing import List, Literal, Optional

from pydantic import BaseModel, Field


MEDICAL_DISCLAIMER = (
    "This assistant provides general first-aid guidance only and is not a substitute "
    "for professional medical advice, diagnosis, or treatment. In a medical emergency, "
    "call your local emergency number immediately."
)


class VideoItem(BaseModel):
    id: str
    title: str
    channel: str


class ImageItem(BaseModel):
    url: str
    alt: str


class MediaBundle(BaseModel):
    images: List[ImageItem] = Field(default_factory=list)
    videos: List[VideoItem] = Field(default_factory=list)


class ChatMessage(BaseModel):
    role: Literal["user", "assistant"]
    content: str


class ChatRequest(BaseModel):
    message: str
    history: List[ChatMessage] = Field(default_factory=list)
    session_id: Optional[str] = None
    language: str = "en"


class ChatResponse(BaseModel):
    reply: str
    severity: Literal["low", "medium", "critical"]
    emergency_type: Optional[str] = None
    emergency_title: Optional[str] = None
    steps: List[str] = Field(default_factory=list)
    dos: List[str] = Field(default_factory=list)
    donts: List[str] = Field(default_factory=list)
    seek_help_when: str = ""
    call_emergency: bool = False
    media: Optional[MediaBundle] = None
    disclaimer: str = MEDICAL_DISCLAIMER


class Hospital(BaseModel):
    name: str
    address: str
    distance: Optional[str] = None
    lat: float
    lon: float


class SessionSummary(BaseModel):
    session_id: str
    summary: str
    severity: str
    emergency_type: Optional[str] = None
