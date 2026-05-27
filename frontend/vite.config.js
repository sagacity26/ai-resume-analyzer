import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';
// For GitHub Pages, set VITE_BASE=/your-repo-name/ at build time:
//   VITE_BASE=/ai-resume-analyzer/ npm run build
// Locally `npm run dev` uses '/' regardless.
export default defineConfig(function (_a) {
    var command = _a.command;
    return ({
        plugins: [react()],
        base: command === 'build' ? (process.env.VITE_BASE || '/') : '/',
        server: {
            port: 5173,
        },
        build: {
            outDir: 'dist',
            sourcemap: false,
        },
    });
});
