"""Resume information extractor.

Takes cleaned resume text → calls the LLM with a strict JSON schema → returns
a validated `ResumeData` object. The LLM never touches the cache or anything
HTTP-shaped; that's the API layer's job.
"""
from __future__ import annotations

import json
import logging

from app.schemas.resume import ResumeData
from app.services.llm_client import get_llm

logger = logging.getLogger(__name__)

# We embed the JSON schema in the system prompt so Qwen knows exactly what
# fields to emit. Using `model_json_schema()` keeps prompt and code in sync —
# add a field to the Pydantic model and the prompt updates automatically.
_RESUME_SCHEMA_JSON = json.dumps(
    ResumeData.model_json_schema(), ensure_ascii=False, indent=2
)

SYSTEM_PROMPT = f"""你是专业的简历解析助手。请从用户提供的简历文本中抽取结构化信息，并严格按照以下 JSON Schema 返回 JSON：

```json
{_RESUME_SCHEMA_JSON}
```

要求：
1. 只返回 JSON，不要任何解释性文字、markdown 标记或代码块。
2. 找不到的字段使用 null（字符串字段）或空数组（列表字段），不要编造。
3. skills 字段应去重，使用规范化大小写（例如 "Python"、"Kubernetes"、"React"）。
4. years_of_experience 为浮点数，按工作经历日期累加；无工作经历则为 0。
5. summary 控制在 50 字以内，中文。
6. 电话保留原始格式（包括 + 和 -）。
"""


def extract_resume(text: str) -> ResumeData:
    """Extract structured resume data from cleaned text."""
    if not text.strip():
        return ResumeData()

    # Cap input to keep token usage and latency predictable.
    # 15k chars covers ~99% of resumes; longer ones are typically padded.
    truncated = text[:15_000]
    if len(text) > 15_000:
        logger.info("Resume text truncated from %d to 15000 chars", len(text))

    user_prompt = f"以下是简历原文，请抽取信息：\n\n{truncated}"

    return get_llm().extract_structured(
        system_prompt=SYSTEM_PROMPT,
        user_prompt=user_prompt,
        schema_model=ResumeData,
    )
