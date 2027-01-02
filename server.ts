import { spawn } from 'node:child_process';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import express, { type Request, type Response } from 'express';

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);

const PYTHON_RUNNER = path.join(__dirname, 'backend', 'trace_runner.py');
const PORT = Number(process.env.PORT || 3000);
const IS_PROD = process.env.NODE_ENV === 'production';

interface PythonResponse<T = unknown> {
  ok: boolean;
  data?: T;
  error?: string;
}

function runPython<T = unknown>(action: string, payload: unknown): Promise<T> {
  return new Promise((resolve, reject) => {
    const child = spawn('python3', [PYTHON_RUNNER], {
      cwd: __dirname,
      stdio: ['pipe', 'pipe', 'pipe'],
    });

    let stdout = '';
    let stderr = '';
    let finished = false;

    const timer = setTimeout(() => {
      if (!finished) {
        finished = true;
        child.kill('SIGKILL');
        reject(new Error('Python computation timed out. Try a smaller puzzle configuration.'));
      }
    }, 12000);

    child.stdout.on('data', (chunk: Buffer) => {
      stdout += chunk.toString('utf8');
      if (stdout.length > 25 * 1024 * 1024) {
        if (!finished) {
          finished = true;
          clearTimeout(timer);
          child.kill('SIGKILL');
          reject(new Error('Trace output exceeded maximum safe size.'));
        }
      }
    });

    child.stderr.on('data', (chunk: Buffer) => {
      stderr += chunk.toString('utf8');
    });

    child.on('error', (err: Error) => {
      if (!finished) {
        finished = true;
        clearTimeout(timer);
        reject(err);
      }
    });

    child.on('close', () => {
      if (finished) return;
      finished = true;
      clearTimeout(timer);

      try {
        const parsed = JSON.parse(stdout) as PythonResponse<T>;
        if (!parsed.ok) {
          reject(new Error(parsed.error || 'Python solver returned an error.'));
          return;
        }
        resolve(parsed.data as T);
      } catch {
        reject(new Error(stderr.trim() || 'Invalid response from Python solver.'));
      }
    });

    child.stdin.write(JSON.stringify({ action, payload }));
    child.stdin.end();
  });
}

async function createServer() {
  const app = express();
  app.use(express.json({ limit: '1mb' }));

  app.get('/api/health', (_req: Request, res: Response) => {
    res.json({ ok: true, engine: 'python3', runner: 'backend/trace_runner.py' });
  });

  app.post('/api/trace', async (req: Request, res: Response) => {
    try {
      const data = await runPython('trace', req.body || {});
      res.json({ ok: true, data });
    } catch (error) {
      const message = error instanceof Error ? error.message : 'Failed to run trace.';
      res.status(400).json({ ok: false, error: message });
    }
  });

  app.post('/api/compare', async (req: Request, res: Response) => {
    try {
      const data = await runPython('compare', req.body || {});
      res.json({ ok: true, data });
    } catch (error) {
      const message = error instanceof Error ? error.message : 'Failed to run comparison.';
      res.status(400).json({ ok: false, error: message });
    }
  });

  app.post('/api/remaining', async (req: Request, res: Response) => {
    try {
      const data = await runPython('remaining', req.body || {});
      res.json({ ok: true, data });
    } catch (error) {
      const message = error instanceof Error ? error.message : 'Failed to count candidates.';
      res.status(400).json({ ok: false, error: message });
    }
  });

  app.post('/api/feedback', async (req: Request, res: Response) => {
    try {
      const data = await runPython('feedback', req.body || {});
      res.json({ ok: true, data });
    } catch (error) {
      const message = error instanceof Error ? error.message : 'Failed to calculate feedback.';
      res.status(400).json({ ok: false, error: message });
    }
  });

  app.post('/api/random-secret', async (req: Request, res: Response) => {
    try {
      const data = await runPython('random_secret', req.body || {});
      res.json({ ok: true, data });
    } catch (error) {
      const message = error instanceof Error ? error.message : 'Failed to generate secret.';
      res.status(400).json({ ok: false, error: message });
    }
  });

  if (!IS_PROD) {
    const { createServer: createViteServer } = await import('vite');
    const vite = await createViteServer({
      server: { middlewareMode: true },
      appType: 'spa',
    });
    app.use(vite.middlewares);
  } else {
    const distDir = path.join(__dirname, 'dist');
    if (fs.existsSync(distDir)) {
      app.use(express.static(distDir));
      app.get('*', (_req: Request, res: Response) => {
        res.sendFile(path.join(distDir, 'index.html'));
      });
    }
  }

  app.listen(PORT, '0.0.0.0', () => {
    console.log(`Server listening on http://localhost:${PORT}`);
  });
}

createServer().catch((err) => {
  console.error('Failed to start server:', err);
  process.exit(1);
});
