import json
import os
from datetime import datetime

class LearningLogger:
    def __init__(self, log_file="learning_log.json"):
        self.log_file = log_file
        if not os.path.exists(self.log_file):
            with open(self.log_file, "w") as f:
                json.dump([], f)

    def log_entry(self, repo, issue, logic_learned, style_notes):
        entry = {
            "date": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "repo": repo,
            "issue": issue,
            "logic_learned": logic_learned,
            "style_notes": style_notes
        }
        
        with open(self.log_file, "r") as f:
            data = json.load(f)
        
        data.append(entry)
        
        with open(self.log_file, "w") as f:
            json.dump(data, f, indent=4)
            
    def get_logs(self):
        with open(self.log_file, "r") as f:
            return json.load(f)
