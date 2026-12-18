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
  tempRoot = await mkdtemp(path.join(os.tmpdir(), "workmesh-updates-e2e-"));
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
db_name='workmesh_updates_e2e'
db_user='workmesh_updates_e2e'
db_password='workmesh_updates_e2e'
with admin_engine.connect() as conn:
    conn.execute(text("DROP DATABASE IF EXISTS workmesh_updates_e2e"))
    conn.execute(text("DROP ROLE IF EXISTS workmesh_updates_e2e"))
    conn.execute(text("CREATE USER workmesh_updates_e2e WITH PASSWORD 'workmesh_updates_e2e'"))
    conn.execute(text("CREATE DATABASE workmesh_updates_e2e OWNER workmesh_updates_e2e"))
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

async function uiLogin(page: Page, email: string, password: string) {
  await page.goto(uiBase);
  await page.getByRole("heading", { name: "Sign in" }).waitFor();
  await page.getByLabel("Email").fill(email);
  await page.getByLabel("Password").fill(password);
  await page.getByRole("button", { name: "Sign in" }).click();
  await page.getByRole("heading", { name: "Your projects" }).waitFor();
}

async function submitUpdate(page: Page, currentWork: string, options: { url?: string; text?: string } = {}) {
  await page.getByLabel("Completed work").fill("Completed registration API");
  await page.getByLabel("Current work").fill(currentWork);
  await page.getByLabel("Status").selectOption("in_progress");
  await page.getByLabel("Priority").selectOption("high");
  await page.getByLabel("Blocker").fill("Need clarification on password reset.");
  await page.getByLabel("Next step").fill("Finish validation.");
  await page.getByLabel("Reference URL").fill(options.url ?? "");
  await page.getByLabel("Document text").fill(options.text ?? "");
  await Promise.all([
    page.waitForResponse((r) => r.url().includes("/api/v1/tasks/") && r.url().endsWith("/updates") && r.request().method() === "POST"),
    page.getByRole("button", { name: "Share task update" }).click(),
  ]);
}

test.describe("US3 work updates workflow", () => {
  test("assignee submits structured updates and append-only history is visible", async ({ page, request }) => {
    test.setTimeout(180000);
    await startProcesses();
    try {
      const suffix = Date.now();
      const manager = { email: `wmgr+${suffix}@example.com`, name: "Update Manager", password: "password123" };
      const employee = { email: `wemp+${suffix}@example.com`, name: "Update Employee", password: "password123" };
      const outsider = { email: `wout+${suffix}@example.com`, name: "Update Outsider", password: "password123" };
      const taskTitle = `Work update task ${suffix}`;

      const mgr = await registerAndLogin(request, manager.email, manager.name, manager.password);
      const emp = await registerAndLogin(request, employee.email, employee.name, employee.password);
      const out = await registerAndLogin(request, outsider.email, outsider.name, outsider.password);

      const projectRes = await apiPost(request, "/api/v1/projects", mgr.token, {
        name: `Update Project ${suffix}`,
        description: "US3 workflow",
      });
      expect(projectRes.status()).toBe(201);
      const project = await projectRes.json();

      const addRes = await apiPost(request, `/api/v1/projects/${project.id}/members`, mgr.token, {
        email: employee.email,
        role: "employee",
      });
      expect(addRes.status(), await addRes.text()).toBe(201);

      const taskRes = await apiPost(request, `/api/v1/projects/${project.id}/tasks`, mgr.token, {
        title: taskTitle,
        description: "Track structured updates",
        assignee_id: emp.user.id,
        status: "todo",
        priority: "medium",
      });
      expect(taskRes.status(), await taskRes.text()).toBe(201);
      const task = await taskRes.json();

      // Manager is not the assignee; outsider has no project membership.
      const managerPost = await apiPost(request, `/api/v1/tasks/${task.id}/updates`, mgr.token, {
        completed_work: "x", current_work: "y", status: "todo", priority: "low", blocker: "b", next_step: "n",
      });
      expect(managerPost.status()).toBe(403);
      const outsiderGet = await request.get(`${apiBase}/api/v1/tasks/${task.id}/updates`, {
        headers: { Authorization: `Bearer ${out.token}` },
      });
      expect(outsiderGet.status()).toBe(404);

      // Assigned employee opens task detail through the UI.
      await uiLogin(page, employee.email, employee.password);
      console.log("US3 CHECKPOINT: before Open project");
await page.getByRole("button", { name: "Open project" }).first().click();
console.log("US3 CHECKPOINT: project opened");
      console.log("US3 CHECKPOINT: before Open tasks");
await page.getByRole("button", { name: "Tasks", exact: true }).click();
console.log("US3 CHECKPOINT: tasks opened");
      console.log("US3 CHECKPOINT: waiting for Tasks heading");
await page.getByRole("heading", { name: `Tasks - Update Project ${suffix}` }).waitFor({ timeout: 15000 });
console.log("US3 CHECKPOINT: Tasks heading visible");
      console.log("US3 CHECKPOINT: locating task card");
      const updateTaskCard = page.locator("article", { hasText: taskTitle });
      await expect(updateTaskCard).toHaveCount(1, { timeout: 15000 });
      console.log("US3 CHECKPOINT: task card found");

      const detailButton = updateTaskCard.getByRole("button", { name: "View details" });
      await expect(detailButton).toBeVisible({ timeout: 15000 });
      console.log("US3 CHECKPOINT: View details visible");

      await detailButton.click({ timeout: 15000 });
      console.log("US3 CHECKPOINT: View details clicked");

      await expect(page.getByRole("heading", { name: `Task - ${taskTitle}` })).toBeVisible({ timeout: 15000 });
      console.log("US3 CHECKPOINT: task detail heading visible");

      await expect(page.locator("form[aria-label='Work update form']")).toBeVisible({ timeout: 15000 });
      console.log("US3 CHECKPOINT: work update form visible");

      // Invalid evidence URL is rejected with a visible validation error.
      await page.getByLabel("Completed work").fill("Completed registration API");
      await page.getByLabel("Current work").fill("Implementing login API");
      await page.getByLabel("Blocker").fill("Need clarification on password reset.");
      await page.getByLabel("Next step").fill("Finish validation.");
      await page.getByLabel("Reference URL").fill("ftp://example.com/docs");
      console.log("US3 CHECKPOINT: submit invalid URL");
await page.getByRole("button", { name: "Share task update" }).click();
      console.log("US3 CHECKPOINT: invalid URL alert checked");
await expect(page.getByRole("alert")).toContainText(/HTTP or HTTPS/i);

      // Valid URL evidence submission.
      await page.getByLabel("Reference URL").fill("https://example.com/pr/12");
      await Promise.all([
        page.waitForResponse((r) => r.url().includes(`/api/v1/tasks/${task.id}/updates`) && r.request().method() === "POST"),
        page.getByRole("button", { name: "Share task update" }).click(),
      ]);
      console.log("US3 CHECKPOINT: saved message visible");
await expect(page.getByText("Work update saved.")).toBeVisible();
      const history = page.locator("section").filter({ has: page.getByRole("heading", { name: "Work update history" }) });
      console.log("US3 CHECKPOINT: first history record checked");
await expect(history.locator("article")).toHaveCount(1);
      await expect(history.locator("article").first()).toContainText("Implementing login API");
      await expect(history.getByRole("link", { name: "https://example.com/pr/12" })).toBeVisible();

      // Correction is a new record; the original remains unchanged.
      console.log("US3 CHECKPOINT: submit correction");
await submitUpdate(page, "Writing integration tests", { text: "Relevant document excerpt." });
      console.log("US3 CHECKPOINT: two history records checked");
await expect(history.locator("article")).toHaveCount(2);
      await expect(history.locator("article").nth(0)).toContainText("Writing integration tests");
      await expect(history.locator("article").nth(1)).toContainText("Implementing login API");
      await expect(history.locator("article").nth(1)).toContainText("https://example.com/pr/12");
      await expect(history.locator("article").nth(0)).toContainText("Relevant document excerpt.");

      console.log("US3 CHECKPOINT: reading API history");
const apiHistory = await request.get(`${apiBase}/api/v1/tasks/${task.id}/updates`, {
        headers: { Authorization: `Bearer ${mgr.token}` },
      });
      expect(apiHistory.status()).toBe(200);
      const apiItems = (await apiHistory.json()).items as { current_work: string }[];
      expect(apiItems).toHaveLength(2);
      expect(apiItems[0].current_work).toBe("Writing integration tests");
      expect(apiItems[1].current_work).toBe("Implementing login API");

      // Approved non-assignee can view history but cannot submit.
      console.log("US3 CHECKPOINT: sign out employee / manager transition");
await page.getByRole("button", { name: "Sign out" }).click();
      await uiLogin(page, manager.email, manager.password);
      await page.goto(`${uiBase}/#/projects/${project.id}/tasks/${task.id}`);
      await expect(page.getByRole("heading", { name: `Task - ${taskTitle}` })).toBeVisible();
      await expect(page.locator("form[aria-label='Work update form']")).toHaveCount(0);
      await expect(page.getByText("Only the current assignee can submit work updates.")).toBeVisible();
      await expect(page.locator("section").filter({ has: page.getByRole("heading", { name: "Work update history" }) }).locator("article")).toHaveCount(2);

      // Non-member cannot view task history.
      console.log("US3 CHECKPOINT: sign out employee / manager transition");
await page.getByRole("button", { name: "Sign out" }).click();
      await uiLogin(page, outsider.email, outsider.password);
      await page.goto(`${uiBase}/#/projects/${project.id}/tasks/${task.id}`);
      await expect(page.getByRole("alert")).toContainText(/not found/i);
    } finally {
      await stopProcesses();
    }
  });
});
