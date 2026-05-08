import os
import gc
import stat
import time
import git
import shutil
import subprocess


def _force_remove_readonly(func, path, exc_info):
    """Error handler for shutil.rmtree — forces deletion of read-only files (Windows .git lock fix)."""
    try:
        os.chmod(path, stat.S_IWRITE | stat.S_IREAD)
        func(path)
    except Exception:
        pass


def _nuke_directory(path):
    """Forcefully delete a directory on Windows, handling all lock scenarios."""
    if not os.path.exists(path):
        return

    # Attempt 1: shutil with permission override
    try:
        shutil.rmtree(path, onerror=_force_remove_readonly)
        if not os.path.exists(path):
            return
    except Exception:
        pass

    # Attempt 2: Force garbage collect (releases GitPython handles) then retry
    gc.collect()
    time.sleep(0.5)
    try:
        shutil.rmtree(path, onerror=_force_remove_readonly)
        if not os.path.exists(path):
            return
    except Exception:
        pass

    # Attempt 3: Use Windows rd /s /q as nuclear option
    try:
        subprocess.run(
            ["cmd", "/c", "rd", "/s", "/q", path],
            capture_output=True, timeout=15
        )
        if not os.path.exists(path):
            return
    except Exception:
        pass

    # Attempt 4: Rename and move on (so clone can proceed to a fresh dir)
    try:
        dead_name = path + f"_dead_{int(time.time())}"
        os.rename(path, dead_name)
        return
    except Exception:
        pass

    raise Exception(f"Cannot delete {path}. Close any editors/terminals using this folder and retry.")


class WorkspaceManager:
    def __init__(self, base_dir="temp_repos"):
        self.base_dir = os.path.abspath(base_dir)
        if not os.path.exists(self.base_dir):
            os.makedirs(self.base_dir)

    def clone_repo(self, repo_url, repo_name):
        """Clone a repo. Always does a fresh clone to avoid stale remote issues."""
        local_path = os.path.join(self.base_dir, repo_name.replace("/", "_"))

        # Force-delete any previous clone (handles Windows .git locks)
        _nuke_directory(local_path)

        try:
            git.Repo.clone_from(
                repo_url,
                local_path,
                multi_options=["--config core.longpaths=true", "--depth=1"],
                allow_unsafe_options=True
            )
            return local_path
        except Exception as e:
            # Clean up partial clone
            try:
                _nuke_directory(local_path)
            except Exception:
                pass
            raise Exception(f"Git Clone Failed: {str(e)}")

    def create_branch(self, repo_path, branch_name):
        """Create and checkout a new branch from the current HEAD."""
        repo = git.Repo(repo_path)
        # Unshallow if needed so we can push properly
        try:
            repo.git.fetch("--unshallow")
        except Exception:
            pass  # Not a shallow clone, that's fine
        new_branch = repo.create_head(branch_name)
        new_branch.checkout()
        return branch_name

    def apply_changes(self, repo_path, file_path, new_content):
        """Write new content to a file, creating directories as needed."""
        full_path = os.path.join(repo_path, file_path)
        parent_dir = os.path.dirname(full_path)
        if parent_dir:
            os.makedirs(parent_dir, exist_ok=True)
        with open(full_path, "w", encoding="utf-8") as f:
            f.write(new_content)
        return True

    def commit_and_push(self, repo_path, message, remote_name="origin"):
        """Stage all changes, commit, and push to the remote."""
        repo = git.Repo(repo_path)
        repo.git.add(A=True)

        # Check if there are actual changes to commit
        if not repo.is_dirty() and not repo.untracked_files:
            raise Exception("No changes detected to commit. The fix may have generated empty content.")

        repo.index.commit(message)
        branch = repo.active_branch.name
        repo.git.push(remote_name, branch)
        return True

    def cleanup(self, repo_path):
        """Remove a cloned repository."""
        try:
            _nuke_directory(repo_path)
        except Exception:
            pass
