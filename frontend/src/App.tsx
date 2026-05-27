import { useState } from 'react';
import { JobMatcher } from './components/JobMatcher';
import { MatchResult } from './components/MatchResult';
import { ResumeDetail } from './components/ResumeDetail';
import { ResumeUpload } from './components/ResumeUpload';
import type { MatchResponse, ResumeUploadResponse } from './types';

export default function App() {
  const [upload, setUpload] = useState<ResumeUploadResponse | null>(null);
  const [match, setMatch] = useState<MatchResponse | null>(null);

  return (
    <div className="relative z-10 min-h-screen">
      <Header />

      <main className="mx-auto max-w-6xl px-6 pb-24 pt-12">
        <div className="grid gap-12 lg:grid-cols-2 lg:gap-16">
          {/* LEFT: input flow */}
          <div className="space-y-12">
            <ResumeUpload
              onUploaded={(r) => {
                setUpload(r);
                setMatch(null);
              }}
            />
            <JobMatcher upload={upload} onMatched={setMatch} />
          </div>

          {/* RIGHT: outputs */}
          <div className="space-y-8 lg:sticky lg:top-8 lg:max-h-[calc(100vh-4rem)] lg:overflow-y-auto">
            {match && <MatchResult result={match} />}
            {upload && <ResumeDetail upload={upload} />}
            {!upload && <EmptyState />}
          </div>
        </div>
      </main>

      <Footer />
    </div>
  );
}

function Header() {
  return (
    <header className="border-b border-ink/10">
      <div className="mx-auto flex max-w-6xl items-baseline justify-between px-6 py-6">
        <div className="flex items-baseline gap-3">
          <span className="font-mono text-[10px] uppercase tracking-widest text-rust">
            v0.1
          </span>
          <h1 className="font-display text-3xl tracking-tightest">
            简历智析<span className="text-rust">.</span>
          </h1>
        </div>
        <nav className="font-mono text-xs uppercase tracking-widest text-mute">
          <span className="hidden sm:inline">PDF → 结构化 → JD 匹配</span>
        </nav>
      </div>
    </header>
  );
}

function EmptyState() {
  return (
    <div className="border border-dashed border-ink/15 p-10 text-center">
      <p className="font-display text-lg tracking-tight text-mute">
        上传一份简历，看看 AI 怎么读它。
      </p>
      <p className="mt-2 font-mono text-xs text-mute">
        所有解析在本服务侧完成，不留存原始 PDF。
      </p>
    </div>
  );
}

function Footer() {
  return (
    <footer className="border-t border-ink/10">
      <div className="mx-auto flex max-w-6xl items-center justify-between px-6 py-6 font-mono text-[10px] uppercase tracking-widest text-mute">
        <span>Aliyun FC × Qwen × FastAPI</span>
        <a
          href="https://github.com/"
          className="underline-offset-4 hover:text-rust hover:underline"
        >
          GitHub →
        </a>
      </div>
    </footer>
  );
}
