import os
import time
from github import Github, GithubException
from dotenv import load_dotenv

load_dotenv()

class GitHubManager:
    def __init__(self, token=None):
        self.token = token or os.getenv("GITHUB_TOKEN")
        self.g = None
        if self.token:
            self.authenticate(self.token)

    def authenticate(self, token):
        self.token = token.strip()
        self.g = Github(self.token)
        try:
            self.g.get_user().login
            return True
        except Exception:
            self.g = None
            return False

    def search_good_first_issues(self, language, custom_query=""):
        query = f'label:"good first issue" language:{language} is:issue state:open {custom_query}'
        issues = self.g.search_issues(query)
        results = []
        for issue in issues[:15]:
            results.append({
                "title": issue.title,
                "repo": issue.repository.full_name,
                "url": issue.html_url,
                "labels": [l.name for l in issue.labels],
                "created_at": issue.created_at.strftime("%Y-%m-%d")
            })
        return results

    def get_repo_details(self, repo_full_name):
        repo = self.g.get_repo(repo_full_name)
        details = {
            "name": repo.full_name,
            "description": repo.description or "",
            "default_branch": repo.default_branch,
            "readme": "",
            "contributing": ""
        }
        try:
            details["readme"] = repo.get_readme().decoded_content.decode("utf-8", errors="replace")
        except Exception:
            details["readme"] = ""
        try:
            # Try common contributing file paths
            for path in ["CONTRIBUTING.md", "contributing.md", ".github/CONTRIBUTING.md"]:
                try:
                    content = repo.get_contents(path)
                    details["contributing"] = content.decoded_content.decode("utf-8", errors="replace")
                    break
                except Exception:
                    continue
        except Exception:
            details["contributing"] = ""
        return details

    def fork_repo(self, repo_full_name):
        try:
            repo = self.g.get_repo(repo_full_name)
            user = self.g.get_user()
            print(f"Attempting fork of {repo_full_name} with user {user.login}")

            # Check if fork already exists
            try:
                existing_fork = self.g.get_repo(f"{user.login}/{repo.name}")
                if existing_fork:
                    print(f"Fork already exists: {existing_fork.full_name}")
                    auth_url = existing_fork.clone_url.replace("https://", f"https://{self.token}@")
                    return auth_url, existing_fork.full_name
            except Exception:
                pass  # Fork doesn't exist yet, create it

            fork = user.create_fork(repo)

            # Wait for GitHub to propagate the fork (critical for large repos)
            print("Waiting for fork propagation...")
            for i in range(12):
                time.sleep(5)
                try:
                    check = self.g.get_repo(fork.full_name)
                    if check:
                        print(f"Fork ready after {(i+1)*5}s")
                        break
                except Exception:
                    continue

            auth_url = fork.clone_url.replace("https://", f"https://{self.token}@")
            return auth_url, fork.full_name
        except GithubException as e:
            if e.status == 403:
                raise Exception(
                    f"PERMISSION ERROR: Token lacks fork permissions. "
                    f"Status: {e.status}, Message: {e.data.get('message', 'Unknown')}"
                )
            raise Exception(f"Fork failed: {e.data.get('message', str(e))}")

    def create_pull_request(self, repo_full_name, title, body, head, base=None):
        repo = self.g.get_repo(repo_full_name)
        if not base:
            base = repo.default_branch

        user_login = self.g.get_user().login
        full_head = f"{user_login}:{head}"

        try:
            pr = repo.create_pull(title=title, body=body, head=full_head, base=base)
            return pr.html_url
        except GithubException as e:
            error_msg = e.data.get("message", str(e))
            errors = e.data.get("errors", [])
            detail = "; ".join([f"{err.get('field','?')}: {err.get('code','?')}" for err in errors])
            raise Exception(f"PR Creation Failed: {error_msg} [{detail}]")
