import type { MatchResponse } from '../types';

interface Props {
  result: MatchResponse;
}

const GRADE_COLORS: Record<string, string> = {
  A: 'text-forest',
  B: 'text-ink',
  C: 'text-amber-700',
  D: 'text-rust',
};

export function MatchResult({ result }: Props) {
  const { total_score, grade, breakdown, matched_skills, missing_skills, explanation, cached } = result;

  return (
    <div className="space-y-6 border border-ink/10 bg-white/40 p-6">
      <header className="flex items-center justify-between border-b border-ink/10 pb-4">
        <div>
          <h3 className="font-display text-xl tracking-tight">匹配结果</h3>
          {cached && (
            <span className="font-mono text-[10px] uppercase text-mute">
              ↻ 来自缓存
            </span>
          )}
        </div>
        <div className="flex items-baseline gap-3">
          <span className={`font-display text-6xl tracking-tightest ${GRADE_COLORS[grade] || ''}`}>
            {total_score.toFixed(1)}
          </span>
          <span className={`font-display text-2xl ${GRADE_COLORS[grade] || ''}`}>
            {grade}
          </span>
        </div>
      </header>

      <section>
        <h4 className="mb-3 font-mono text-[10px] uppercase tracking-widest text-rust">
          — 分项得分
        </h4>
        <div className="space-y-2">
          <ScoreBar label="技能匹配" value={breakdown.skill_match} weight="40%" />
          <ScoreBar label="经验相关" value={breakdown.experience_match} weight="25%" />
          <ScoreBar label="学历匹配" value={breakdown.education_match} weight="15%" />
          <ScoreBar label="关键词覆盖" value={breakdown.keyword_overlap} weight="20%" />
          {breakdown.llm_qualitative !== null && breakdown.llm_qualitative !== undefined && (
            <ScoreBar
              label="AI 整体评估"
              value={breakdown.llm_qualitative}
              weight="30% 混合"
              accent
            />
          )}
        </div>
      </section>

      <section className="grid grid-cols-2 gap-6">
        <div>
          <h4 className="mb-2 font-mono text-[10px] uppercase tracking-widest text-forest">
            ✓ 命中技能
          </h4>
          {matched_skills.length === 0 ? (
            <p className="text-sm text-mute">无</p>
          ) : (
            <div className="flex flex-wrap gap-1.5">
              {matched_skills.map((s) => (
                <span
                  key={s}
                  className="border border-forest/40 bg-forest/5 px-2 py-0.5 font-mono text-xs text-forest"
                >
                  {s}
                </span>
              ))}
            </div>
          )}
        </div>
        <div>
          <h4 className="mb-2 font-mono text-[10px] uppercase tracking-widest text-rust">
            ✗ 缺失技能
          </h4>
          {missing_skills.length === 0 ? (
            <p className="text-sm text-mute">无</p>
          ) : (
            <div className="flex flex-wrap gap-1.5">
              {missing_skills.map((s) => (
                <span
                  key={s}
                  className="border border-rust/40 bg-rust/5 px-2 py-0.5 font-mono text-xs text-rust"
                >
                  {s}
                </span>
              ))}
            </div>
          )}
        </div>
      </section>

      <section className="border-t border-ink/10 pt-3">
        <h4 className="mb-2 font-mono text-[10px] uppercase tracking-widest text-mute">
          — 综合解读
        </h4>
        <p className="text-sm leading-relaxed text-ink/90 text-balance">{explanation}</p>
      </section>
    </div>
  );
}

function ScoreBar({
  label,
  value,
  weight,
  accent,
}: {
  label: string;
  value: number;
  weight: string;
  accent?: boolean;
}) {
  return (
    <div>
      <div className="flex items-baseline justify-between text-xs">
        <span className="font-medium">{label}</span>
        <span className="font-mono">
          <span className={accent ? 'text-rust' : 'text-ink'}>
            {value.toFixed(0)}
          </span>
          <span className="ml-2 text-[10px] uppercase text-mute">{weight}</span>
        </span>
      </div>
      <div className="mt-1 h-1.5 bg-ink/5">
        <div
          className={accent ? 'h-full bg-rust' : 'h-full bg-ink'}
          style={{ width: `${Math.min(100, value)}%` }}
        />
      </div>
    </div>
  );
}
