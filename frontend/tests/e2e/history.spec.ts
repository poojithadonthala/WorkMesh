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

async function waitForHttp(url: string, timeoutMs = 60000): Promise<void> {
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
  tempRoot = await mkdtemp(path.join(os.tmpdir(), "workmesh-history-e2e-"));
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
db_name='workmesh_history_e2e'
db_user='workmesh_history_e2e'
db_password='workmesh_history_e2e'
with admin_engine.connect() as conn:
    conn.execute(text("DROP DATABASE IF EXISTS workmesh_history_e2e"))
    conn.execute(text("DROP ROLE IF EXISTS workmesh_history_e2e"))
    conn.execute(text("CREATE USER workmesh_history_e2e WITH PASSWORD 'workmesh_history_e2e'"))
    conn.execute(text("CREATE DATABASE workmesh_history_e2e OWNER workmesh_history_e2e"))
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
      env: { ...((globalThis as unknown as { process: { env: Record<string, string | undefined> } }).process.env), VITE_API_BASE_URL: apiBase },
      stdio: ["ignore", "pipe", "pipe"],
    },
  );
  uiProc.stdout.on("data", (d) => appendLog("ui:out", d));
  uiProc.stderr.on("data", (d) => appendLog("ui:err", d));

  await waitForHttp(uiBase, 60000);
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
        return;
      } catch {
        await delay(500);
      }
    }
    // best-effort cleanup on Windows; temp dir can remain locked briefly
  }
}

async function apiPost(request: APIRequestContext, path: string, token: string | undefined, data: unknown) {
  return await request.post(`${apiBase}${path}`, {
    data,
    headers: token ? { Authorization: `Bearer ${token}` } : undefined,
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

async function createTask(
  request: APIRequestContext,
  projectId: string,
  token: string,
  title: string,
  assigneeId: string,
  status: string,
  priority: string,
) {
  const res = await apiPost(request, `/api/v1/projects/${projectId}/tasks`, token, {
    title,
    description: "History workflow",
    assignee_id: assigneeId,
    status,
    priority,
  });
  expect(res.status(), await res.text()).toBe(201);
  return (await res.json()) as { id: string; title: string };
}

async function submitUpdate(
  request: APIRequestContext,
  taskId: string,
  token: string,
  blocker: string,
  status: string,
) {
  const res = await apiPost(request, `/api/v1/tasks/${taskId}/updates`, token, {
    completed_work: "Completed setup",
    current_work: `Work for ${blocker}`,
    status,
    priority: "high",
    blocker,
    next_step: "Continue work",
  });
  expect(res.status(), await res.text()).toBe(201);
}

async function uiLogin(page: Page, email: string, password: string) {
  console.log("LOGIN: goto");
  await page.goto(uiBase, { waitUntil: "domcontentloaded", timeout: 15000 });
  console.log("LOGIN: waiting Sign in");
  await page.getByRole("heading", { name: "Sign in" }).waitFor({ timeout: 15000 });
  console.log("LOGIN: filling credentials");
  await page.getByLabel("Email").fill(email);
  await page.getByLabel("Password").fill(password);
  console.log("LOGIN: clicking Sign in");
  await page.getByRole("button", { name: "Sign in" }).click({ timeout: 15000 });
  await page.waitForTimeout(2000);
  console.log("LOGIN URL AFTER CLICK:", page.url());
  console.log("LOGIN VISIBLE TEXT:", (await page.locator("body").innerText()).slice(0, 3000));
  console.log("LOGIN: waiting Projects");
  await page.getByRole("button", { name: "Account" }).waitFor({ timeout: 15000 });
  console.log("LOGIN: completed");
}

test.describe("US4 history workflow", () => {
  test("members filter read-only history and blocked work is visible on dashboard", async ({ page, request }) => {
    test.setTimeout(180000);
    await startProcesses();
    try {
      const suffix = Date.now();
      const manager = { email: `hmgr+${suffix}@example.com`, name: "History Manager", password: "password123" };
      const employee = { email: `hemp+${suffix}@example.com`, name: "History Employee", password: "password123" };
      const outsider = { email: `hout+${suffix}@example.com`, name: "History Outsider", password: "password123" };

      const mgr = await registerAndLogin(request, manager.email, manager.name, manager.password);
      const emp = await registerAndLogin(request, employee.email, employee.name, employee.password);
      await registerAndLogin(request, outsider.email, outsider.name, outsider.password);

      const projectRes = await apiPost(request, "/api/v1/projects", mgr.token, {
        name: `History Project ${suffix}`,
        description: "US4 workflow",
      });
      expect(projectRes.status()).toBe(201);
      const project = await projectRes.json();

      const addRes = await apiPost(request, `/api/v1/projects/${project.id}/members`, mgr.token, {
        email: employee.email,
        role: "employee",
      });
      expect(addRes.status(), await addRes.text()).toBe(201);
      const empProjectsRes = await request.get(`${apiBase}/api/v1/projects?limit=20&offset=0`, {
        headers: { Authorization: `Bearer ${emp.token}` },
      });
      console.log("EMPLOYEE PROJECT LIST:", await empProjectsRes.text());

      const taskA = await createTask(request, project.id, mgr.token, `Task A ${suffix}`, emp.user.id, "todo", "medium");
      const taskB = await createTask(request, project.id, mgr.token, `Task B ${suffix}`, mgr.user.id, "in_progress", "low");
      const taskC = await createTask(request, project.id, mgr.token, `Blocked ${suffix}`, emp.user.id, "blocked", "high");

      await submitUpdate(request, taskA.id, emp.token, "alpha", "todo");
      await submitUpdate(request, taskB.id, mgr.token, "beta", "in_progress");
      await submitUpdate(request, taskA.id, emp.token, "gamma", "in_progress");
      await submitUpdate(request, taskC.id, emp.token, "blocked-work", "blocked");

      page.on("console", (msg) => console.log("BROWSER CONSOLE:", msg.type(), msg.text()));
      page.on("pageerror", (err) => console.log("BROWSER ERROR:", err.message));
      await uiLogin(page, employee.email, employee.password);
      console.log("AFTER LOGIN URL:", page.url());
      page.setDefaultTimeout(15000);
      console.log("E2E: clicking Open project");
      await page.getByRole("button", { name: "Open project" }).first().click();
      console.log("E2E: project opened");
      console.log("E2E: waiting Open history");
      await page.getByRole("button", { name: "Project activity", exact: true }).waitFor({ timeout: 15000 });
      console.log("E2E: clicking Open history");
      await page.getByRole("button", { name: "Project activity", exact: true }).click();
      await expect(page.getByRole("heading", { name: "History" })).toBeVisible();
      await expect(page.getByLabel("Project filter")).toHaveValue(project.id);

      const historyList = page.locator("[aria-label='Work update history list']");
      await expect(historyList.locator("article")).toHaveCount(4);
      await expect(historyList.locator("article").first()).toContainText("blocked-work");
      await expect(historyList.locator("article").last()).toContainText("alpha");
      await expect(page.getByRole("button", { name: /submit|edit|delete/i })).toHaveCount(0);

      await page.getByLabel("Task filter").selectOption(taskA.id);
      await expect(historyList.locator("article")).toHaveCount(2);
      await expect(historyList).toContainText("gamma");
      await expect(historyList).toContainText("alpha");
      await expect(historyList).not.toContainText("beta");

      await page.getByLabel("Task filter").selectOption("");
      await page.getByLabel("Member filter").selectOption(mgr.user.id);
      await expect(historyList.locator("article")).toHaveCount(1);
      await expect(historyList).toContainText("beta");

      await page.getByLabel("Member filter").selectOption("");
      await expect(historyList.locator("article")).toHaveCount(4);

      // Dashboard surfaces the same project's blocked task and latest blocker.
      await page.goto(`${uiBase}/#/projects/${project.id}/dashboard`);
      await expect(page.getByRole("heading", { name: `Dashboard - History Project ${suffix}` })).toBeVisible();
      await expect(page.locator("section").filter({ has: page.getByRole("heading", { name: "Blocked tasks" }) }))
        .toContainText(taskC.title);
      await expect(page.locator("section").filter({ has: page.getByRole("heading", { name: "Blocked tasks" }) }))
        .toContainText("blocked-work");

      // Non-member cannot open project history.
      await page.getByRole("button", { name: "Sign out" }).click();
      await uiLogin(page, outsider.email, outsider.password);
      await page.goto(`${uiBase}/#/projects/${project.id}/history`);
      await expect(page.getByRole("alert")).toContainText(/not found/i);
    } finally {
      await stopProcesses();
    }
  });
});
