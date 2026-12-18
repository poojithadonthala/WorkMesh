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
  tempRoot = await mkdtemp(path.join(os.tmpdir(), "workmesh-e2e-"));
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
db_name='workmesh_e2e'
db_user='workmesh_e2e'
db_password='workmesh_e2e'
with admin_engine.connect() as conn:
    conn.execute(text("DROP DATABASE IF EXISTS workmesh_e2e"))
    conn.execute(text("DROP ROLE IF EXISTS workmesh_e2e"))
    conn.execute(text("CREATE USER workmesh_e2e WITH PASSWORD 'workmesh_e2e'"))
    conn.execute(text("CREATE DATABASE workmesh_e2e OWNER workmesh_e2e"))
admin_engine.dispose()

app_url = admin_uri.set(drivername='postgresql+psycopg2', username=db_user, password=db_password, database=db_name)
os.environ['DATABASE_URL'] = app_url.render_as_string(hide_password=False)
os.environ['CORS_ORIGINS'] = os.environ.get('E2E_CORS_ORIGINS', 'http://127.0.0.1:5173')

# run migrations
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

async function uiLogin(page: Page, email: string, password: string) {
  await page.goto(uiBase);
  await page.getByRole("heading", { name: "Sign in" }).waitFor();
  await page.getByLabel("Email").fill(email);
  await page.getByLabel("Password").fill(password);
  await page.getByRole("button", { name: /Sign in/ }).click();
  await page.getByRole("heading", { name: "Your projects" }).waitFor();
}

test.describe("US2 tasks workflow", () => {
  test("manager creates/reassigns and employee has status-only access; non-member blocked", async ({ page, request }) => {
    test.setTimeout(60000);
    await startProcesses();
    try {
    const suffix = Date.now();
    const manager = { email: `manager+${suffix}@example.com`, name: "Manager User", password: "password123" };
    const employee = { email: `employee+${suffix}@example.com`, name: "Employee User", password: "password123" };
    const outsider = { email: `outsider+${suffix}@example.com`, name: "Outsider User", password: "password123" };

    const mgr = await registerAndLogin(request, manager.email, manager.name, manager.password);
    const emp = await registerAndLogin(request, employee.email, employee.name, employee.password);
    const out = await registerAndLogin(request, outsider.email, outsider.name, outsider.password);

    const projectRes = await apiPost(request, "/api/v1/projects", mgr.token, {
      name: `E2E Project ${suffix}`,
      description: "Task workflow",
    });
    expect(projectRes.status()).toBe(201);
    const project = await projectRes.json();

    const addRes = await apiPost(request, `/api/v1/projects/${project.id}/members`, mgr.token, {
      email: employee.email,
      role: "employee",
    });
    expect(addRes.status(), await addRes.text()).toBe(201);

    // Manager creates and assigns task in UI.
    console.log("CHECKPOINT: manager login");
    await uiLogin(page, manager.email, manager.password);
    console.log("CHECKPOINT: open project");
    await page.getByRole("button", { name: "Open" }).first().click();
    console.log("CHECKPOINT: open tasks");
    await page.getByRole("button", { name: "Tasks", exact: true }).click();
    console.log("CHECKPOINT: tasks heading");
    await page.getByRole("heading", { name: `Tasks - E2E Project ${suffix}` }).waitFor();
    await expect(page.getByText("My role:")).toContainText("manager");

    const createForm = page.locator("form").filter({ has: page.getByRole("button", { name: "Create task" }) });
    await createForm.getByLabel("Title").fill("Develop login API");
    await createForm.getByLabel("Description").fill("Implement login endpoint");
    await createForm.getByLabel("Assignee").selectOption(emp.user.id);
    await createForm.getByLabel("Priority").selectOption("high");
    await createForm.getByLabel("Status").selectOption("todo");
    await Promise.all([
      page.waitForResponse((r) => r.url().includes(`/api/v1/projects/${project.id}/tasks`) && r.request().method() === "POST"),
      createForm.getByRole("button", { name: "Create task" }).click(),
    ]);
    await expect(page.getByText("Task created.")).toBeVisible();
    await expect(page.getByText("Develop login API")).toBeVisible();
    await expect(page.getByText("Implement login endpoint")).toBeVisible();
    const taskCard = page.locator("article", { hasText: "Develop login API" });
    await expect(taskCard).toContainText("high priority");


    // Manager reassigns to self then back to employee.
    await taskCard.getByLabel("Assignee for Develop login API").selectOption(mgr.user.id);
    await taskCard.getByRole("button", { name: "Save assignee" }).click();
    await expect(page.getByText("Task updated.")).toBeVisible();
    await expect(taskCard).toContainText(manager.name);

    await taskCard.getByLabel("Assignee for Develop login API").selectOption(emp.user.id);
    await taskCard.getByRole("button", { name: "Save assignee" }).click();
    await expect(page.getByText("Task updated.")).toBeVisible();
    await expect(taskCard).toContainText(employee.name);

    // Assigned employee can view and update own status only.
    await page.getByRole("button", { name: "Sign out" }).click();
    await uiLogin(page, employee.email, employee.password);
    console.log("CHECKPOINT: open project");
    await page.getByRole("button", { name: "Open" }).first().click();
    console.log("CHECKPOINT: open tasks");
    await page.getByRole("button", { name: "Tasks", exact: true }).click();
    await expect(page.getByText("My role:")).toContainText("employee");

    const empTaskCard = page.locator("article", { hasText: "Develop login API" });
    await expect(empTaskCard.getByLabel("Priority for Develop login API")).toBeDisabled();
    await expect(empTaskCard.getByRole("button", { name: "Save assignee" })).toHaveCount(0);

    await empTaskCard.getByLabel("Status for Develop login API").selectOption("in_progress");
    await expect(page.getByText("Task updated.")).toBeVisible();
    await expect(empTaskCard).toContainText("In Progress");

    // Employee cannot change priority / reassign (API enforced) and UI shows API errors appropriately.
    const tasksRes = await request.get(`${apiBase}/api/v1/projects/${project.id}/tasks?limit=20&offset=0`, {
      headers: { Authorization: `Bearer ${emp.token}` },
    });
    expect(tasksRes.status()).toBe(200);
    const taskId = (await tasksRes.json()).items[0].id as string;
    const forbiddenPatch = await request.patch(`${apiBase}/api/v1/tasks/${taskId}`, {
      headers: { Authorization: `Bearer ${emp.token}` },
      data: { priority: "low" },
    });
    expect(forbiddenPatch.status()).toBe(403);
    const forbiddenBody = await forbiddenPatch.json();
    expect(forbiddenBody.code).toBe("FORBIDDEN");

    // Real UI error path: force the next PATCH to fail and verify the page renders the error.
    await page.route(`**/api/v1/tasks/${taskId}`, async (route) => {
      if (route.request().method() === "PATCH") {
        await route.fulfill({
          status: 403,
          contentType: "application/json",
          body: JSON.stringify({ detail: "Only the project manager can change priority or assignee.", code: "FORBIDDEN" }),
        });
        return;
      }
      await route.continue();
    });
    await empTaskCard.getByLabel("Status for Develop login API").selectOption("blocked");
    await expect(page.getByRole("alert")).toContainText("Only the project manager can change priority or assignee.");

    // Non-member cannot access project tasks (API + UI).
    const nonMemberList = await request.get(`${apiBase}/api/v1/projects/${project.id}/tasks`, {
      headers: { Authorization: `Bearer ${out.token}` },
    });
    expect(nonMemberList.status()).toBe(404);
    expect((await nonMemberList.json()).code).toBe("NOT_FOUND");

    await page.getByRole("button", { name: "Sign out" }).click();
    await uiLogin(page, outsider.email, outsider.password);
    await page.goto(`${uiBase}/#/projects/${project.id}/tasks`);
    await expect(page.getByRole("heading", { name: /Tasks/ })).toBeVisible();
    await expect(page.getByRole("alert")).toContainText(/not found/i);
    } finally {
      await stopProcesses();
    }
  });
});
