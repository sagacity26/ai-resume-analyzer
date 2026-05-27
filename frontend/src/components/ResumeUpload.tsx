import { useRef, useState } from 'react';
import type { ResumeUploadResponse } from '../types';
import { uploadResume } from '../api/client';

interface Props {
  onUploaded: (result: ResumeUploadResponse) => void;
}

export function ResumeUpload({ onUploaded }: Props) {
  const inputRef = useRef<HTMLInputElement>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [dragOver, setDragOver] = useState(false);
  const [filename, setFilename] = useState<string | null>(null);

  async function handleFile(file: File) {
    setError(null);
    setBusy(true);
    setFilename(file.name);
    try {
      const result = await uploadResume(file);
      onUploaded(result);
    } catch (err) {
      setError(err instanceof Error ? err.message : '上传失败');
      setFilename(null);
    } finally {
      setBusy(false);
    }
  }

  function onDrop(e: React.DragEvent<HTMLDivElement>) {
    e.preventDefault();
    setDragOver(false);
    const file = e.dataTransfer.files[0];
    if (file) void handleFile(file);
  }

  return (
    <div className="space-y-3">
      <div className="flex items-baseline justify-between">
        <h2 className="font-display text-2xl tracking-tightest">
          <span className="text-rust">01</span>
          <span className="ml-3">上传简历</span>
        </h2>
        <span className="font-mono text-xs text-mute">PDF / 单文件 / ≤10MB</span>
      </div>

      <div
        onDragOver={(e) => {
          e.preventDefault();
          setDragOver(true);
        }}
        onDragLeave={() => setDragOver(false)}
        onDrop={onDrop}
        onClick={() => !busy && inputRef.current?.click()}
        className={[
          'group relative cursor-pointer border-2 border-dashed transition-all',
          'px-6 py-10 text-center',
          dragOver ? 'border-rust bg-rust/5' : 'border-ink/20 hover:border-ink/40',
          busy && 'opacity-60 cursor-wait',
        ]
          .filter(Boolean)
          .join(' ')}
      >
        <input
          ref={inputRef}
          type="file"
          accept="application/pdf,.pdf"
          className="hidden"
          onChange={(e) => {
            const file = e.target.files?.[0];
            if (file) void handleFile(file);
          }}
        />

        {busy ? (
          <div className="space-y-2">
            <div className="font-mono text-sm text-mute">
              解析中 · {filename}
            </div>
            <Spinner />
          </div>
        ) : filename ? (
          <div className="space-y-1">
            <div className="font-mono text-sm">{filename}</div>
            <div className="text-xs text-mute">点击或拖拽以替换</div>
          </div>
        ) : (
          <div className="space-y-2">
            <div className="text-lg">拖拽 PDF 到这里 · 或点击选择文件</div>
            <div className="font-mono text-xs text-mute">
              本地解析 + LLM 抽取，约 5–15 秒
            </div>
          </div>
        )}
      </div>

      {error && (
        <div className="border-l-2 border-rust pl-3 font-mono text-xs text-rust">
          {error}
        </div>
      )}
    </div>
  );
}

function Spinner() {
  return (
    <div className="inline-flex items-center gap-2 font-mono text-xs text-mute">
      <span className="inline-block h-3 w-3 animate-spin rounded-full border-2 border-ink/30 border-t-rust" />
      处理中…
    </div>
  );
}
