import { expect, test, type APIRequestContext, type Page } from "@playwright/test";
import { spawn } from "node:child_process";
type Proc = ReturnType<typeof spawn>;
import { mkdtemp, rm, writeFile } from "node:fs/promises";
import net from "node:net";
import os from "node:os";
import path from "node:path";
import { setTimeout as delay } from "node:timers/promises";
import { fileURLToPath } from "node:url";

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);
const repoRoot = path.resolve(__dirname, "../../..");
const backendDir = path.join(repoRoot, "backend");
const frontendDir = path.join(repoRoot, "frontend");
const pythonExe = "D:\\tmp\\opencode\\venv312\\Scripts\\python.exe";

let apiProc: Proc | undefined;
let uiProc: Proc | undefined;
let apiBase = "";
let uiBase = "";
let tempRoot = "";
let logs = "";

function appendLog(name: string, chunk: unknown) {
  logs += `[${name}] ${String(chunk)}`;
  if (logs.length > 20000) logs = logs.slice(-20000);
}

async function getFreePort(): Promise<number> {
  return await new Promise((resolve, reject) => {
    const srv = net.createServer();
    srv.listen(0, "127.0.0.1", () => {
      const addr = srv.address();
      if (!addr || typeof addr === "string") {
        srv.close(() => reject(new Error("Failed to allocate port")));
        return;
      }
      const port = addr.port;
      srv.close((err: unknown) => (err ? reject(err as Error) : resolve(port)));
    });
  });
}

async function waitForHttp(url: string, timeoutMs = 90000): Promise<void> {
  const start = Date.now();
  while (Date.now() - start < timeoutMs) {
    try {
      const res = await fetch(url);
      if (res.ok || res.status === 401 || res.status === 404) return;
    } catch {
      // retry
    }
    await delay(500);
  }
  throw new Error(`Timed out waiting for ${url}\n${logs}`);
}

async function startProcesses() {
  tempRoot = await mkdtemp(path.join(os.tmpdir(), "workmesh-dash-e2e-"));
  const pgData = path.join(tempRoot, "pgdata");
  const apiPort = await getFreePort();
  const uiPort = await getFreePort();
  apiBase = `http://127.0.0.1:${apiPort}`;
  uiBase = `http://127.0.0.1:${uiPort}`;

  const bootstrapPy = path.join(tempRoot, "run_backend.py");
  await writeFile(
    bootstrapPy,
    `
import os, shutil, subprocess, sys
from pathlib import Path
import pgserver
from sqlalchemy import text
from sqlalchemy.engine import make_url
from sqlalchemy import create_engine

pgdata = Path(os.environ['WORKMESH_TEST_PGDATA'])
if pgdata.exists():
    shutil.rmtree(pgdata, ignore_errors=True)
pgdata.mkdir(parents=True, exist_ok=True)
pg = pgserver.get_server(str(pgdata), cleanup_mode='stop')
admin_uri = make_url(pg.get_uri(database='postgres'))

admin_engine = create_engine(admin_uri.set(drivername='postgresql+psycopg2'), isolation_level='AUTOCOMMIT', future=True)
db_name='workmesh_dash_e2e'
db_user='workmesh_dash_e2e'
db_password='workmesh_dash_e2e'
with admin_engine.connect() as conn:
    conn.execute(text("DROP DATABASE IF EXISTS workmesh_dash_e2e"))
    conn.execute(text("DROP ROLE IF EXISTS workmesh_dash_e2e"))
    conn.execute(text("CREATE USER workmesh_dash_e2e WITH PASSWORD 'workmesh_dash_e2e'"))
    conn.execute(text("CREATE DATABASE workmesh_dash_e2e OWNER workmesh_dash_e2e"))
admin_engine.dispose()

app_url = admin_uri.set(drivername='postgresql+psycopg2', username=db_user, password=db_password, database=db_name)
os.environ['DATABASE_URL'] = app_url.render_as_string(hide_password=False)
os.environ['CORS_ORIGINS'] = os.environ.get('E2E_CORS_ORIGINS', 'http://127.0.0.1:5173')

subprocess.check_call([sys.executable, '-m', 'alembic', '-c', 'alembic.ini', 'upgrade', 'head'], cwd=os.environ['BACKEND_DIR'])

from workmesh.db.session import configure_engine
configure_engine(os.environ['DATABASE_URL'])

import uvicorn
try:
    uvicorn.run('workmesh.main:app', host='127.0.0.1', port=int(os.environ['E2E_API_PORT']), log_level='warning')
finally:
    try:
        pg.cleanup()
    except Exception:
        pass
`,
    "utf-8",
  );

  apiProc = spawn(pythonExe, [bootstrapPy], {
    cwd: backendDir,
    env: {
      ...process.env,
      PYTHONPATH: "src",
      BACKEND_DIR: backendDir,
      WORKMESH_TEST_PGDATA: pgData,
      E2E_API_PORT: String(apiPort),
      E2E_CORS_ORIGINS: uiBase,
    },
    stdio: ["ignore", "pipe", "pipe"],
  });
  apiProc.stdout.on("data", (d) => appendLog("api:out", d));
  apiProc.stderr.on("data", (d) => appendLog("api:err", d));

  await waitForHttp(`${apiBase}/health`, 90000);

  uiProc = spawn(
    "cmd.exe",
    ["/c", "npm", "run", "dev", "--", "--host", "127.0.0.1", "--port", String(uiPort)],
    {
      cwd: frontendDir,
      env: { ...process.env, VITE_API_BASE_URL: apiBase },
      stdio: ["ignore", "pipe", "pipe"],
    },
  );
  uiProc.stdout.on("data", (d) => appendLog("ui:out", d));
  uiProc.stderr.on("data", (d) => appendLog("ui:err", d));

  await waitForHttp(uiBase, 90000);
}

async function stopProcesses() {
  for (const proc of [uiProc, apiProc]) {
    if (proc && !proc.killed) {
      try { proc.kill(); } catch { /* ignore */ }
    }
  }
  await delay(1500);
  if (tempRoot) {
    for (let i = 0; i < 5; i++) {
      try {
        await rm(tempRoot, { recursive: true, force: true });
        break;
      } catch {
        await delay(500);
      }
    }
  }
}

async function apiPost(request: APIRequestContext, urlPath: string, token: string | undefined, body: unknown) {
  return request.post(`${apiBase}${urlPath}`, {
    headers: token ? { Authorization: `Bearer ${token}` } : undefined,
    data: body,
  });
}

async function registerAndLogin(request: APIRequestContext, email: string, fullName: string, password: string) {
  const reg = await apiPost(request, "/api/v1/auth/register", undefined, { email, full_name: fullName, password });
  expect(reg.status(), `register ${email}: ${await reg.text()}`).toBe(201);
  const login = await apiPost(request, "/api/v1/auth/login", undefined, { email, password });
  expect(login.status(), `login ${email}: ${await login.text()}`).toBe(200);
  const body = await login.json();
  return { token: body.access_token as string, user: body.user as { id: string; email: string; full_name: string } };
}

async function uiLogin(page: Page, email: string, password: string) {
  await page.goto(uiBase);
  await page.getByRole("heading", { name: "Sign in" }).waitFor();
  await page.getByLabel("Email").fill(email);
  await page.getByLabel("Password").fill(password);
  await page.getByRole("button", { name: /Sign in/ }).click();
  await page.waitForTimeout(3000); console.log("LOGIN STATE:", await page.locator("body").innerText());
}

test.describe("Dashboard E2E (T086)", () => {
  test("manager sees blocked tasks and recent activity after updates", async ({ page, request }) => {
    test.setTimeout(240000);
    await startProcesses();
    try {
      const suffix = Date.now();
      const manager = { email: `dmgr_${suffix}@example.com`, name: "Dash Manager", password: "password123" };
      const employee = { email: `demp_${suffix}@example.com`, name: "Dash Employee", password: "password123" };

      const mgr = await registerAndLogin(request, manager.email, manager.name, manager.password);
      const emp = await registerAndLogin(request, employee.email, employee.name, employee.password);

      const projectRes = await apiPost(request, "/api/v1/projects", mgr.token, {
        name: `DashProj ${suffix}`,
        description: "dashboard e2e",
      });
      expect(projectRes.status()).toBe(201);
      const project = await projectRes.json();

      const addRes = await apiPost(request, `/api/v1/projects/${project.id}/members`, mgr.token, {
        email: employee.email,
        role: "employee",
      });
      expect(addRes.status(), await addRes.text()).toBe(201);

      const taskRes = await apiPost(request, `/api/v1/projects/${project.id}/tasks`, mgr.token, {
        title: `Blocked Task ${suffix}`,
        description: "needs attention",
        assignee_id: emp.user.id,
        status: "blocked",
        priority: "high",
      });
      expect(taskRes.status(), await taskRes.text()).toBe(201);
      const task = await taskRes.json();

      const updRes = await apiPost(request, `/api/v1/tasks/${task.id}/updates`, emp.token, {
        completed_work: "Investigated issue",
        current_work: "Waiting on dependency",
        status: "blocked",
        priority: "high",
        blocker: "External API not available",
        next_step: "Retry when service is up",
      });
      expect(updRes.status(), await updRes.text()).toBe(201);

      console.log("E2E STEP: login"); await uiLogin(page, manager.email, manager.password); console.log("E2E STEP: projects loaded");
      console.log("E2E STEP: opening project"); await page.getByRole("button", { name: "Open project" }).first().click(); console.log("E2E STEP: project opened");
      console.log("E2E STEP: opening dashboard"); await page.getByRole("button", { name: "Overview", exact: true }).click(); console.log("E2E STEP: dashboard opened");
      await expect(page.getByRole("heading", { name: new RegExp(`Dashboard - DashProj ${suffix}`) })).toBeVisible();
      await expect(page.getByText("Blocked tasks")).toBeVisible();
      await expect(page.getByText(`Blocked Task ${suffix}`, { exact: true })).toBeVisible();
      await expect(page.getByRole("region", { name: "Blocked tasks" }).getByText(/Latest blocker: External API not available/)).toBeVisible();
      await expect(page.getByText("Recent activity")).toBeVisible();
    } finally {
      await stopProcesses();
    }
  });
});
