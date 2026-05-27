"""Job-description analyzer.

Same shape as the resume extractor: cleaned text → LLM → validated Pydantic.
"""
from __future__ import annotations

import json
import logging

from app.schemas.job import JobRequirements
from app.services.llm_client import get_llm

logger = logging.getLogger(__name__)

_JD_SCHEMA_JSON = json.dumps(
    JobRequirements.model_json_schema(), ensure_ascii=False, indent=2
)

SYSTEM_PROMPT = f"""你是岗位描述分析助手。请从招聘 JD 中抽取结构化信息，并严格按照以下 JSON Schema 返回 JSON：

```json
{_JD_SCHEMA_JSON}
```

要求：
1. 只返回 JSON，不要任何解释性文字或代码块。
2. 区分 required_skills（必须掌握）与 preferred_skills（加分项）。
3. min_years_experience 为浮点数；JD 未说明则为 null。
4. min_education 使用 学士/硕士/博士/大专/不限 之一；未说明则为 null。
5. keywords 包含行业、领域、工具、产品名等其他重要词。
6. 所有列表项要去重，使用规范化大小写。
"""


def analyze_jd(jd_text: str) -> JobRequirements:
    if not jd_text.strip():
        return JobRequirements()

    truncated = jd_text[:8_000]
    user_prompt = f"以下是岗位 JD，请抽取要求：\n\n{truncated}"

    return get_llm().extract_structured(
        system_prompt=SYSTEM_PROMPT,
        user_prompt=user_prompt,
        schema_model=JobRequirements,
    )
