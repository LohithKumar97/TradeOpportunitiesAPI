from __future__ import annotations

from pydantic import BaseModel, Field


class ErrorResponse(BaseModel):
    detail: str = Field(..., examples=["Rate limit exceeded"])


class AnalyzeReportResponse(BaseModel):
    report: str = Field(..., description="Markdown report", examples=["# Market Analysis\\n\\n## Overview\\n..."])

