import type { ResumeUploadResponse } from '../types';

interface Props {
  upload: ResumeUploadResponse;
}

export function ResumeDetail({ upload }: Props) {
  const { data, cached, page_count, raw_text_length, resume_id } = upload;
  const { basic_info: basic, job_intent: intent, background, skills } = data;

  return (
    <div className="space-y-6 border border-ink/10 bg-white/40 p-6">
      <header className="flex items-baseline justify-between border-b border-ink/10 pb-3">
        <div>
          <h3 className="font-display text-xl tracking-tight">
            {basic.name || '未识别姓名'}
          </h3>
          {data.summary && (
            <p className="mt-1 text-sm text-mute text-balance">{data.summary}</p>
          )}
        </div>
        <div className="text-right font-mono text-[10px] uppercase text-mute">
          <div>{page_count} 页 · {raw_text_length} 字符</div>
          <div>{cached ? '↻ 缓存命中' : '✓ 新解析'}</div>
        </div>
      </header>

      <Section label="基本信息">
        <Field label="电话" value={basic.phone} />
        <Field label="邮箱" value={basic.email} />
        <Field label="地址" value={basic.address} />
      </Section>

      {(intent.target_position || intent.expected_salary) && (
        <Section label="求职意向">
          <Field label="目标岗位" value={intent.target_position} />
          <Field label="期望薪资" value={intent.expected_salary} />
        </Section>
      )}

      <Section label="背景">
        <Field
          label="工作年限"
          value={
            background.years_of_experience !== null &&
            background.years_of_experience !== undefined
              ? `${background.years_of_experience} 年`
              : null
          }
        />
        {background.education.length > 0 && (
          <div className="col-span-2 space-y-1">
            <div className="font-mono text-[10px] uppercase tracking-wider text-mute">
              教育经历
            </div>
            {background.education.map((edu, i) => (
              <div key={i} className="text-sm">
                {[edu.school, edu.degree, edu.major].filter(Boolean).join(' · ')}
                {edu.start_date && (
                  <span className="ml-2 font-mono text-xs text-mute">
                    {edu.start_date} – {edu.end_date || '至今'}
                  </span>
                )}
              </div>
            ))}
          </div>
        )}
      </Section>

      {background.work_experiences.length > 0 && (
        <Section label="工作经历">
          <div className="col-span-2 space-y-3">
            {background.work_experiences.map((w, i) => (
              <div key={i} className="border-l-2 border-ink/15 pl-3">
                <div className="text-sm font-medium">
                  {w.title}
                  {w.company && <span className="text-mute"> @ {w.company}</span>}
                </div>
                {(w.start_date || w.end_date) && (
                  <div className="font-mono text-xs text-mute">
                    {w.start_date} – {w.end_date || '至今'}
                  </div>
                )}
                {w.description && (
                  <p className="mt-1 text-sm text-ink/80">{w.description}</p>
                )}
              </div>
            ))}
          </div>
        </Section>
      )}

      {background.projects.length > 0 && (
        <Section label="项目经历">
          <div className="col-span-2 space-y-3">
            {background.projects.map((p, i) => (
              <div key={i} className="border-l-2 border-ink/15 pl-3">
                <div className="text-sm font-medium">{p.name}</div>
                {p.description && (
                  <p className="mt-0.5 text-sm text-ink/80">{p.description}</p>
                )}
                {p.tech_stack.length > 0 && (
                  <div className="mt-1 flex flex-wrap gap-1">
                    {p.tech_stack.map((t) => (
                      <span
                        key={t}
                        className="bg-sand/50 px-1.5 py-0.5 font-mono text-[10px]"
                      >
                        {t}
                      </span>
                    ))}
                  </div>
                )}
              </div>
            ))}
          </div>
        </Section>
      )}

      {skills.length > 0 && (
        <Section label="技能">
          <div className="col-span-2 flex flex-wrap gap-1.5">
            {skills.map((s) => (
              <span
                key={s}
                className="border border-ink/15 bg-cream px-2 py-0.5 font-mono text-xs"
              >
                {s}
              </span>
            ))}
          </div>
        </Section>
      )}

      <footer className="border-t border-ink/10 pt-3 font-mono text-[10px] text-mute">
        resume_id: {resume_id.slice(0, 16)}…
      </footer>
    </div>
  );
}

function Section({
  label,
  children,
}: {
  label: string;
  children: React.ReactNode;
}) {
  return (
    <section>
      <h4 className="mb-2 font-mono text-[10px] uppercase tracking-widest text-rust">
        — {label}
      </h4>
      <div className="grid grid-cols-2 gap-x-6 gap-y-1.5">{children}</div>
    </section>
  );
}

function Field({ label, value }: { label: string; value?: string | null }) {
  return (
    <div className="text-sm">
      <span className="font-mono text-[10px] uppercase tracking-wider text-mute">
        {label}
      </span>
      <div className="text-ink">{value || <span className="text-mute">—</span>}</div>
    </div>
  );
}
