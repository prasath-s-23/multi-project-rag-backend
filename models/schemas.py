from typing import Any
from pydantic import BaseModel, Field


class AdminLoginRequest(BaseModel):
    password: str


class AdminLoginResponse(BaseModel):
    session_id: str
    created_at: str


class HeartbeatRequest(BaseModel):
    session_id: str


class ProjectCreateRequest(BaseModel):
    name: str = Field(..., min_length=1, max_length=64)
    embedding_model: str | None = None


class ProjectInfo(BaseModel):
    project_id: str
    name: str
    created_at: str
    embedding_model: str
    document_count: int = 0


class RelationRequest(BaseModel):
    project_id: str
    related_project_id: str


class SessionCreateResponse(BaseModel):
    session_id: str
    created_at: str


class ProjectSwitchRequest(BaseModel):
    session_id: str
    project_id: str


class ChatRequest(BaseModel):
    session_id: str
    message: str


class ChatResponse(BaseModel):
    answer: str
    citations: list[dict[str, Any]] = []


class ImportSessionRequest(BaseModel):
    session_id: str
    payload: dict[str, Any]
