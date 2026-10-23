from typing import Any, Literal
from pydantic import BaseModel, Field


class RepoRequest(BaseModel):
    repo_url: str = Field(min_length=1, max_length=500)
    mode: Literal['readme', 'user_manual', 'recommendations'] = 'readme'
    user_feedback: str = Field(default='', max_length=4000)
    context_budget_bytes: int = Field(default=12000, ge=2000, le=24000)


class RepoAnalysisResponse(BaseModel):
    repo_name: str
    file_tree: list[str]
    tech_stack: list[str]
    env_vars: list[str]
    ast_symbols: list[str] = Field(default_factory=list)
    generated_content: str
    mode: str
    commit: str = ''
    metrics: dict[str, Any] = Field(default_factory=dict)
    warnings: list[str] = Field(default_factory=list)
