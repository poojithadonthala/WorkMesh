import { expect, test, type Page } from "@playwright/test";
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
  tempRoot = await mkdtemp(path.join(os.tmpdir(), "workmesh-inv-e2e-"));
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
db_name='workmesh_inv_e2e'
db_user='workmesh_inv_e2e'
db_password='workmesh_inv_e2e'
with admin_engine.connect() as conn:
    conn.execute(text("DROP DATABASE IF EXISTS workmesh_inv_e2e"))
    conn.execute(text("DROP ROLE IF EXISTS workmesh_inv_e2e"))
    conn.execute(text("CREATE USER workmesh_inv_e2e WITH PASSWORD 'workmesh_inv_e2e'"))
    conn.execute(text("CREATE DATABASE workmesh_inv_e2e OWNER workmesh_inv_e2e"))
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

async function uiLogin(page: Page, email: string, password: string) {
  await page.goto(uiBase);
  await page.getByRole("heading", { name: "Sign in" }).waitFor();
  await page.getByLabel("Email").fill(email);
  await page.getByLabel("Password").fill(password);
  await page.getByRole("button", { name: "Sign in" }).click();
  await page.getByRole("heading", { name: "Projects", exact: true }).waitFor();
}

test.describe("US1 invitations workflow (E2E)", () => {
  test("manager generates/revokes and employee redeems via UI flows", async ({ page }) => {
    test.setTimeout(240000);
    await startProcesses();
    try {
      const suffix = Date.now();
      const managerEmail = `mgr_inv_${suffix}@example.com`;
      const employeeEmail = `emp_inv_${suffix}@example.com`;
      const password = "password123";

      // Register manager
      await page.goto(uiBase);
      await page.getByRole("button", { name: "Create one" }).click();
      await page.getByLabel("Full name").fill("Inv Manager");
      await page.getByLabel("Email").fill(managerEmail);
      await page.getByLabel("Password").fill(password);
      await page.getByRole("button", { name: "Register" }).click();
      await page.getByRole("heading", { name: "Sign in" }).waitFor();

      // Login manager
      await uiLogin(page, managerEmail, password);

      // Create project
      await page.getByLabel("Name").fill(`InvProj ${suffix}`);
      await page.getByRole("button", { name: "Create project" }).click();
      await expect(page.getByText(`InvProj ${suffix}`)).toBeVisible();

      // Open project
      await page.getByRole("button", { name: "Open" }).first().click();
      await page.getByRole("heading", { name: "Project members" }).waitFor();

      // Generate invitation
      await page.getByRole("button", { name: "Generate invitation code" }).click();
      const codeBox = page.locator("text=One-time code").first();
      await expect(codeBox).toBeVisible();
      const codeText = await page.locator("code").first().innerText();
      expect(codeText.length).toBeGreaterThan(10);

      // Revoke it
      await page.getByRole("button", { name: "Revoke" }).first().click();
      // after revoke, status should show revoked (best effort)
      await expect(page.getByText(/revoked/i)).toBeVisible();

      // Sign out manager
      await page.getByRole("button", { name: "Sign out" }).click();

      // Register employee
      await page.getByRole("button", { name: "Create one" }).click();
      await page.getByLabel("Full name").fill("Inv Employee");
      await page.getByLabel("Email").fill(employeeEmail);
      await page.getByLabel("Password").fill(password);
      await page.getByRole("button", { name: "Register" }).click();
      await page.getByRole("heading", { name: "Sign in" }).waitFor();

      // Login employee
      await uiLogin(page, employeeEmail, password);

      // Try to join with revoked code -> expect generic not found style error
      await page.getByPlaceholder("Paste invitation code").fill(codeText);
      await page.getByRole("button", { name: "Join project" }).click();
      await expect(page.getByText(/not found/i)).toBeVisible();

    } finally {
      await stopProcesses();
    }
  });
});
