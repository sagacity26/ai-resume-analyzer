import { useState } from 'react';
import { matchResume } from '../api/client';
import type { MatchResponse, ResumeUploadResponse } from '../types';

interface Props {
  upload: ResumeUploadResponse | null;
  onMatched: (result: MatchResponse) => void;
}

const SAMPLE_JD = `高级后端工程师
职责：
- 设计和实现高并发后端服务，使用 Python / Go
- 维护基于 Kubernetes 的微服务架构
- 与数据团队合作建设数据管道
要求：
- 3 年以上后端开发经验，本科及以上
- 熟悉 PostgreSQL、Redis、消息队列
- 熟悉云原生：Docker、Kubernetes
- 加分：开源贡献，分布式系统经验`;

export function JobMatcher({ upload, onMatched }: Props) {
  const [jd, setJd] = useState('');
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const disabled = !upload || busy || jd.trim().length < 10;

  async function handleMatch() {
    if (!upload) return;
    setBusy(true);
    setError(null);
    try {
      const result = await matchResume({
        jobDescription: jd,
        resumeId: upload.resume_id,
      });
      onMatched(result);
    } catch (err) {
      setError(err instanceof Error ? err.message : '匹配失败');
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="space-y-3">
      <div className="flex items-baseline justify-between">
        <h2 className="font-display text-2xl tracking-tightest">
          <span className="text-rust">02</span>
          <span className="ml-3">岗位 JD</span>
        </h2>
        <button
          type="button"
          onClick={() => setJd(SAMPLE_JD)}
          className="font-mono text-xs text-mute underline-offset-4 hover:text-rust hover:underline"
        >
          填入示例
        </button>
      </div>

      <textarea
        value={jd}
        onChange={(e) => setJd(e.target.value)}
        placeholder="粘贴招聘 JD 全文……（至少 10 字符）"
        rows={12}
        className="w-full border border-ink/20 bg-white/40 p-4 text-sm leading-relaxed focus:border-rust focus:outline-none"
      />

      <div className="flex items-center justify-between">
        <span className="font-mono text-xs text-mute">
          {jd.length} 字符
          {!upload && ' · 请先上传简历'}
        </span>
        <button
          type="button"
          onClick={handleMatch}
          disabled={disabled}
          className={[
            'border-2 px-6 py-2 font-mono text-sm uppercase tracking-wider transition-all',
            disabled
              ? 'border-ink/20 text-ink/30 cursor-not-allowed'
              : 'border-ink bg-ink text-cream hover:bg-rust hover:border-rust',
          ].join(' ')}
        >
          {busy ? '匹配中…' : '计算匹配度 →'}
        </button>
      </div>

      {error && (
        <div className="border-l-2 border-rust pl-3 font-mono text-xs text-rust">
          {error}
        </div>
      )}
    </div>
  );
}
