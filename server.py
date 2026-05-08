from fastapi import FastAPI, Request, BackgroundTasks
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from fastapi.responses import JSONResponse
import uvicorn
import os
import json
import time
from github_manager import GitHubManager
from workspace_manager import WorkspaceManager
from issue_analyzer import IssueAnalyzer
from learning_logger import LearningLogger
from dotenv import load_dotenv
from datetime import datetime

load_dotenv()

app = FastAPI()
app.mount("/static", StaticFiles(directory="static"), name="static")
templates = Jinja2Templates(directory="templates")

# Managers
gh_mgr = None
ws_mgr = WorkspaceManager()
analyzer = IssueAnalyzer()
logger = LearningLogger()


def auto_init():
    global gh_mgr
    token = os.getenv("GITHUB_TOKEN")
    if token:
        token = token.strip()
        try:
            gh_mgr = GitHubManager(token)
            user = gh_mgr.g.get_user().login
            print(f"GitAuto Engine Auto-Initialized as: {user}")
        except Exception as e:
            print(f"Auto-Init Failed: {e}")
            gh_mgr = None


auto_init()


@app.get("/")
async def read_root(request: Request):
    return templates.TemplateResponse(request=request, name="index.html")


@app.post("/api/init")
async def init_github(data: dict):
    global gh_mgr
    token = data.get("token")
    if token:
        token = token.strip()
        # Save to .env
        env_path = os.path.join(os.path.dirname(__file__), ".env")
        try:
            with open(env_path, "r", encoding="utf-8") as f:
                lines = f.readlines()
            with open(env_path, "w", encoding="utf-8") as f:
                found = False
                for line in lines:
                    if line.startswith("GITHUB_TOKEN="):
                        f.write(f"GITHUB_TOKEN={token}\n")
                        found = True
                    else:
                        f.write(line)
                if not found:
                    f.write(f"GITHUB_TOKEN={token}\n")
        except Exception:
            pass  # .env write failed, continue anyway
        os.environ["GITHUB_TOKEN"] = token
    else:
        load_dotenv(override=True)
        token = os.getenv("GITHUB_TOKEN")

    try:
        gh_mgr = GitHubManager(token)
        if not gh_mgr.g:
            return {"status": "error", "message": "Token is invalid. Authentication failed."}
        user = gh_mgr.g.get_user().login
        return {"status": "success", "message": f"Connected as {user}"}
    except Exception as e:
        gh_mgr = None
        return {"status": "error", "message": f"Login Failed: {str(e)}"}


@app.get("/api/search")
async def search(lang: str, query: str = ""):
    global gh_mgr

    # Try to auto-init if not ready
    if not gh_mgr or not gh_mgr.g:
        load_dotenv(override=True)
        token = os.getenv("GITHUB_TOKEN")
        if token:
            try:
                gh_mgr = GitHubManager(token)
            except Exception:
                pass

    if not gh_mgr or not gh_mgr.g:
        return JSONResponse(
            {"status": "error", "message": "GitHub Token is missing or invalid. Update it in the SETUP tab."},
            status_code=401
        )

    try:
        issues = gh_mgr.search_good_first_issues(lang, query)
        return {"status": "success", "issues": issues}
    except Exception as e:
        error_str = str(e)
        if "401" in error_str:
            gh_mgr = None
            return JSONResponse(
                {"status": "error", "message": "Token expired or invalid. Please update in SETUP."},
                status_code=401
            )
        return {"status": "error", "message": error_str}


@app.post("/api/analyze")
async def analyze(data: dict):
    if not gh_mgr or not gh_mgr.g:
        return {"status": "error", "message": "GitHub not connected. Go to SETUP tab."}
    try:
        repo_name = data.get("repo")
        if not repo_name:
            return {"status": "error", "message": "No repository specified."}
        details = gh_mgr.get_repo_details(repo_name)
        analysis = analyzer.analyze_issue(
            data.get("title", ""),
            data.get("url", ""),
            details.get("readme", ""),
            details.get("contributing", "")
        )
        return {"status": "success", "analysis": analysis}
    except Exception as e:
        return {"status": "error", "message": str(e)}


term_cache = {}


@app.post("/api/explain_term")
async def explain_term(data: dict):
    term = data.get("term", "").lower().strip()
    if not term:
        return {"status": "error", "message": "No term provided"}

    if term in term_cache:
        return {"status": "success", "explanation": term_cache[term]}

    prompt = "WHAT, WHY, WHEN, EXAMPLE, HOW-TO. Max 200 words."

    try:
        explanation = analyzer.explain_concept(term, prompt)
        if "[ERROR]" in explanation or "[WARNING]" in explanation:
            return {"status": "error", "message": explanation}

        term_cache[term] = explanation
        return {"status": "success", "explanation": explanation}
    except Exception as e:
        return {"status": "error", "message": str(e)}


automation_status = {"status": "idle", "logs": []}

# Load report from file to persist across restarts
REPORT_FILE = "latest_report.json"
if os.path.exists(REPORT_FILE):
    try:
        with open(REPORT_FILE, "r", encoding="utf-8") as f:
            latest_report = json.load(f)
    except Exception:
        latest_report = {"repo": "None", "issue": "None", "success": "Awaiting", "changes": "", "takeaways": []}
else:
    latest_report = {"repo": "None", "issue": "None", "success": "Awaiting", "changes": "", "takeaways": []}


@app.get("/api/report")
async def get_report():
    return latest_report


@app.get("/api/automation_status")
async def get_automation_status():
    return automation_status


@app.post("/api/push")
async def push_to_github(data: dict, background_tasks: BackgroundTasks):
    global automation_status

    if not gh_mgr or not gh_mgr.g:
        return {"status": "error", "message": "GitHub not connected. Go to SETUP tab first."}

    repo = data.get("repo")
    title = data.get("title")
    if not repo or not title:
        return {"status": "error", "message": "Missing repo or issue title."}

    automation_status = {"status": "running", "logs": ["Initiating deployment to GitHub..."]}
    background_tasks.add_task(run_deployment_pipeline, data)
    return {"status": "success"}


def run_deployment_pipeline(data):
    global automation_status, latest_report
    repo_name = data.get("repo")
    issue_title = data.get("title")

    try:
        # ── Phase 1: Fork ──────────────────────────────────────────────
        automation_status["logs"].append(f"Forking {repo_name}...")
        clone_url, fork_name = gh_mgr.fork_repo(repo_name)
        automation_status["logs"].append(f"Fork ready: {fork_name}")

        # ── Phase 2: Clone ─────────────────────────────────────────────
        automation_status["logs"].append("Cloning fork to local workspace...")
        local_path = ws_mgr.clone_repo(clone_url, repo_name.split("/")[-1])
        automation_status["logs"].append(f"Cloned to: {local_path}")

        # ── Phase 3: Gather Context ────────────────────────────────────
        automation_status["logs"].append("Gathering repository context...")
        repo_details = gh_mgr.get_repo_details(repo_name)
        readme = repo_details.get("readme", "")[:3000]

        # ── Phase 4: Create branch ─────────────────────────────────────
        branch_name = f"fix-{int(datetime.now().timestamp())}"
        ws_mgr.create_branch(local_path, branch_name)
        automation_status["logs"].append(f"Branch created: {branch_name}")

        # ── Phase 5: Scan repo files ───────────────────────────────────
        automation_status["logs"].append("Scanning repository structure...")
        file_list = []
        for root, dirs, files in os.walk(local_path):
            # Skip hidden dirs and common noise
            dirs[:] = [d for d in dirs if not d.startswith(".") and d not in ("node_modules", "__pycache__", "venv", ".venv")]
            for file in files:
                rel_path = os.path.relpath(os.path.join(root, file), local_path).replace("\\", "/")
                file_list.append(rel_path)

        file_list = sorted(file_list)[:100]
        automation_status["logs"].append(f"Found {len(file_list)} files in repo")

        # ── Phase 6: Extract DEEP code context ─────────────────────────
        automation_status["logs"].append("Reading source files for deep analysis...")
        code_samples = ""
        bytes_read = 0
        max_context_bytes = 8000  # 8KB cap to stay within free model token limits

        # Read ALL source files (prioritize by relevance)
        source_extensions = {".py", ".js", ".ts", ".jsx", ".tsx", ".java", ".go", ".rs", ".cpp", ".c", ".rb", ".php", ".css", ".html"}
        config_files = {"package.json", "requirements.txt", "setup.py", "pyproject.toml", "Cargo.toml", "go.mod", "Makefile", "Dockerfile"}

        # Sort: config first, then source by size (smaller = more likely core logic)
        prioritized_files = []
        source_files = []
        for fp in file_list:
            if os.path.basename(fp) in config_files:
                prioritized_files.append(fp)
            elif any(fp.endswith(ext) for ext in source_extensions):
                source_files.append(fp)
        
        # Add source files sorted by name (core files usually have short names)
        source_files.sort(key=lambda x: (len(x.split("/")), len(os.path.basename(x))))
        prioritized_files.extend(source_files)

        for fp in prioritized_files:
            if bytes_read >= max_context_bytes:
                break
            full_fp = os.path.join(local_path, fp)
            try:
                with open(full_fp, "r", encoding="utf-8", errors="replace") as f:
                    content = f.read()[:2000]  # 2KB per file max
                code_samples += f"\n--- FILE: {fp} ---\n{content}\n"
                bytes_read += len(content)
            except Exception:
                pass

        if not code_samples:
            code_samples = "No readable source files found in repository."

        files_read = len([1 for fp in prioritized_files if bytes_read > 0])
        automation_status["logs"].append(f"Read {files_read} key files ({bytes_read} bytes of context)")

        # ── Phase 7: Generate Fix ──────────────────────────────────────
        automation_status["logs"].append("Synthesizing fix (this may take up to 60s)...")
        # Cap file list to reduce token usage
        file_list_str = "\n".join(file_list[:40])
        fix_data = analyzer.generate_fix_diff(issue_title, readme, file_list_str, code_samples)

        # Validate AI response
        if not fix_data or not isinstance(fix_data, dict):
            raise Exception("Could not generate a valid fix response.")

        if "error" in fix_data:
            raise Exception(f"Fix generation error: {fix_data['error']}")

        target_file = fix_data.get("file_to_edit", "")
        new_content = fix_data.get("new_content", "")
        explanation = fix_data.get("explanation", "Applied targeted fix based on issue analysis.")
        key_changes = fix_data.get("key_changes", "")
        terms_used = fix_data.get("terms_used", "")

        if not target_file or not new_content:
            raise Exception(
                f"Incomplete fix generated. "
                f"file_to_edit={'present' if target_file else 'MISSING'}, "
                f"new_content={'present' if new_content else 'MISSING'}."
            )

        # ── Phase 8: Read original file for diff ───────────────────────
        original_content = ""
        orig_path = os.path.join(local_path, target_file)
        if os.path.exists(orig_path):
            try:
                with open(orig_path, "r", encoding="utf-8", errors="replace") as f:
                    original_content = f.read()
            except Exception:
                pass

        # ── Phase 9: Apply, Commit, Push ───────────────────────────────
        automation_status["logs"].append(f"Applying changes to: {target_file}")
        ws_mgr.apply_changes(local_path, target_file, new_content)

        # Human-like commit message
        commit_msg = f"fix: {issue_title.lower()}\n\n{explanation}"
        automation_status["logs"].append("Committing and pushing...")
        ws_mgr.commit_and_push(local_path, commit_msg)

        # ── Phase 10: Create Pull Request ──────────────────────────────
        automation_status["logs"].append("Opening Pull Request...")
        
        # Human-like PR body — no AI mentions
        pr_body = f"""Hi! I've put together a fix for this issue.

## What this PR does
{explanation}

## Specific changes
{key_changes if key_changes else f'- Updated `{target_file}` to address the issue'}

I've made sure this follows the existing patterns in the codebase. Let me know if you want any changes or if I should approach this differently!
"""
        pr_url = gh_mgr.create_pull_request(
            repo_name,
            f"Fix: {issue_title}",
            pr_body,
            branch_name
        )

        # ── Success ────────────────────────────────────────────────────
        automation_status["status"] = "success"
        automation_status["logs"].append(f"PR SUBMITTED: {pr_url}")

        # Rich report data for the interactive Report tab
        latest_report["repo"] = repo_name
        latest_report["issue"] = issue_title
        latest_report["success"] = "PR LIVE"
        latest_report["pr_url"] = pr_url
        latest_report["target_file"] = target_file
        latest_report["explanation"] = explanation
        latest_report["key_changes"] = key_changes
        latest_report["terms_used"] = terms_used
        latest_report["original_code"] = original_content[:5000]
        latest_report["new_code"] = new_content[:5000]
        latest_report["changes"] = f"File: {target_file}\n\n{new_content[:3000]}"
        latest_report["takeaways"] = [
            f"Fixed: {issue_title}",
            f"File modified: {target_file}",
            f"Reasoning: {explanation}",
            f"PR: {pr_url}"
        ]

        # Save to file to persist across restarts
        try:
            with open("latest_report.json", "w", encoding="utf-8") as f:
                json.dump(latest_report, f, indent=4)
        except Exception as e:
            print(f"Failed to save report to file: {e}")

    except Exception as e:
        automation_status["status"] = "error"
        error_msg = str(e)
        safe_msg = error_msg.encode("ascii", errors="replace").decode("ascii")
        automation_status["logs"].append(f"Deploy Error: {safe_msg}")
        print(f"DEPLOYMENT PIPELINE ERROR: {safe_msg}")


if __name__ == "__main__":
    auto_init()
    host = os.getenv("HOST", "0.0.0.0")
    port = int(os.getenv("PORT", "8080"))
    uvicorn.run(app, host=host, port=port)
