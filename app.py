import gradio as gr
import pandas as pd
from github_manager import GitHubManager
from workspace_manager import WorkspaceManager
from issue_analyzer import IssueAnalyzer
from learning_logger import LearningLogger
import os
from dotenv import load_dotenv

load_dotenv()

# Initialize Managers
gh_mgr = None
ws_mgr = WorkspaceManager()
analyzer = IssueAnalyzer()
logger = LearningLogger()

def initialize_gh(token):
    global gh_mgr
    try:
        gh_mgr = GitHubManager(token)
        return "[SUCCESS] GitHub Connected Successfully!"
    except Exception as e:
        return f"[ERROR] Error: {str(e)}"

# Try auto-init if token in env
if os.getenv("GITHUB_TOKEN"):
    initialize_gh(os.getenv("GITHUB_TOKEN"))

def search_issues(language, custom_query):
    if not gh_mgr:
        return pd.DataFrame(), "⚠️ Please connect GitHub first in the 'Setup' tab."
    
    issues = gh_mgr.search_good_first_issues(language, custom_query)
    if not issues:
        return pd.DataFrame(), "0 issues found"
    
    df = pd.DataFrame(issues)
    return df, f"Found {len(df)} issues"

def load_issue_details(evt: gr.SelectData, df):
    index = evt.index[0]
    repo_name = df.iloc[index]['repo']
    issue_url = df.iloc[index]['url']
    issue_title = df.iloc[index]['title']
    
    details = gh_mgr.get_repo_details(repo_name)
    
    # Return 5 values to match the UI outputs
    return (
        repo_name,
        issue_url,
        issue_title,
        details['readme'][:5000],
        details['contributing'][:5000]
    )

def start_analysis(repo_name, issue_title, issue_url, readme, contributing):
    analysis = analyzer.analyze_issue(issue_title, "Issue from: " + issue_url, readme, contributing)
    return analysis, gr.update(selected=1) # index 1 is Workspace tab

def get_learning_history():
    logs = logger.get_logs()
    if not logs:
        return pd.DataFrame()
    return pd.DataFrame(logs)

# Premium Theme & CSS
with open("style.css", "r") as f:
    custom_css = f.read()

with gr.Blocks(css=custom_css, title="GitAuto | AI Open Source Contributor") as demo:
    with gr.Column(elem_id="app-header"):
        gr.Markdown("# GitAuto")
        gr.Markdown("### AI-POWERED OPEN SOURCE CONTRIBUTOR")
    
    tabs = gr.Tabs()
    with tabs:
        with gr.Tab("🔍 DISCOVERY", id=0):
            with gr.Row():
                with gr.Column(scale=1):
                    lang_input = gr.Dropdown(
                        choices=["python", "javascript", "typescript", "go", "rust", "java", "cpp"],
                        value="python",
                        label="LANGUAGE ARCHITECTURE"
                    )
                    query_input = gr.Textbox(placeholder="Keywords (bug, fix, docs)...", label="SEARCH MATRIX")
                    search_btn = gr.Button("SCAN ISSUES", variant="primary")
                    status_out = gr.Markdown("System Ready.")
                
                with gr.Column(scale=3):
                    results_df = gr.Dataframe(
                        headers=["title", "repo", "url", "labels", "created_at"],
                        datatype=["str", "str", "str", "str", "str"],
                        interactive=False,
                        label="OPEN OPPORTUNITIES"
                    )
            
            with gr.Row():
                with gr.Column(scale=2):
                    gr.Markdown("## 📦 REPOSITORY INTELLIGENCE")
                    repo_title_box = gr.Textbox(label="TARGET REPO", interactive=False)
                    issue_title_box = gr.Textbox(label="ISSUE TITLE", interactive=False)
                    issue_url_box = gr.Textbox(label="ISSUE URL", interactive=False)
                    
                    with gr.Tabs():
                        with gr.Tab("README"):
                            readme_viewer = gr.Markdown("Select a target to initialize data.")
                        with gr.Tab("GUIDELINES"):
                            contributing_viewer = gr.Markdown("Select a target to initialize rules.")
                
                with gr.Column(scale=1):
                    gr.Markdown("## 🛠️ CORE ACTIONS")
                    analyze_btn = gr.Button("ANALYZE & TEACH", variant="primary", size="lg")
                    gr.Markdown("""
                    **AUTOMATED PIPELINE:**
                    - AI Forking & Cloning
                    - Style Analysis
                    - Logical Plan Generation
                    - Term Extraction
                    """)

        with gr.Tab("💻 WORKSPACE", id=1):
            with gr.Row():
                with gr.Column(scale=2):
                    analysis_output = gr.Markdown("### 🤖 ARCHITECTURAL PLAN\n*Awaiting target analysis...*")
                with gr.Column(scale=1):
                    gr.Markdown("### 🎓 LEARNING TERMINOLOGY")
                    term_explainer = gr.Textbox(label="EXPLAIN THIS TERM", placeholder="e.g. 'PR', 'Linting', 'CI/CD'")
                    explain_btn = gr.Button("EXPLAIN", size="sm")
                    term_output = gr.Markdown("")
                    
                    gr.Markdown("---")
                    gr.Markdown("### 📝 CONTRIBUTION LOG")
                    logic_learned_input = gr.Textbox(label="LOGIC ACQUIRED", lines=3)
                    style_notes_input = gr.Textbox(label="STYLE CONVENTIONS", lines=3)
                    
                    save_learning_btn = gr.Button("LOG & APPROVE", variant="primary")
                    push_pr_btn = gr.Button("PUSH TO GITHUB", variant="secondary")

        with gr.Tab("📈 PROGRESS", id=2):
            with gr.Row():
                gr.Number(value=0, label="PRs DEPLOYED")
                gr.Number(value=0, label="MERGED")
                gr.Number(value=0, label="XP GAINED")
            
            gr.Markdown("### 📓 PERSONAL CHRONICLE")
            log_table = gr.Dataframe(value=get_learning_history(), interactive=False)
            refresh_logs_btn = gr.Button("RELOAD HISTORY")

        with gr.Tab("⚙️ SETUP", id=3):
            gr.Markdown("## ⚡ CONFIGURATION")
            token_input = gr.Textbox(label="GITHUB ACCESS TOKEN", type="password", value=os.getenv("GITHUB_TOKEN", ""))
            openai_input = gr.Textbox(label="OPENROUTER API KEY (FREE)", type="password", value=os.getenv("OPENROUTER_API_KEY", ""))
            save_setup_btn = gr.Button("INITIALIZE ENGINE", variant="primary")
            setup_status = gr.Markdown("")

    # Logic Integration
    def quick_explain(term):
        if not term: return ""
        return f"**{term}**: Intelligence gathering for this term is active..."

    # Event Handlers
    search_btn.click(
        search_issues, 
        inputs=[lang_input, query_input], 
        outputs=[results_df, status_out]
    )
    
    results_df.select(
        load_issue_details,
        inputs=[results_df],
        outputs=[repo_title_box, issue_url_box, issue_title_box, readme_viewer, contributing_viewer]
    )
    
    analyze_btn.click(
        start_analysis,
        inputs=[repo_title_box, issue_title_box, issue_url_box, readme_viewer, contributing_viewer],
        outputs=[analysis_output, tabs]
    )
    
    save_setup_btn.click(
        initialize_gh,
        inputs=[token_input],
        outputs=[setup_status]
    )
    
    explain_btn.click(quick_explain, inputs=[term_explainer], outputs=[term_output])
    
    save_learning_btn.click(
        lambda r, i, l, s: logger.log_entry(r, i, l, s) or get_learning_history(),
        inputs=[repo_title_box, issue_title_box, logic_learned_input, style_notes_input],
        outputs=[log_table]
    )
    
    refresh_logs_btn.click(get_learning_history, outputs=[log_table])

if __name__ == "__main__":
    demo.launch()
