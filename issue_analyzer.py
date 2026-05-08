import openai
import os
import requests
import json
import re
from dotenv import load_dotenv

load_dotenv()

# Fallback models to try if primary fails (in priority order)
FALLBACK_MODELS = [
    "google/gemini-2.0-flash-exp:free",
    "meta-llama/llama-3.2-3b-instruct:free",
    "meta-llama/llama-3-8b-instruct:free",
    "mistralai/mistral-7b-instruct:free",
]

DEFAULT_MODEL = "openrouter/free"


class IssueAnalyzer:
    def __init__(self, api_key=None):
        self.api_key = api_key or os.getenv("OPENROUTER_API_KEY")
        raw_model = os.getenv("AI_MODEL", "openrouter/free")

        # Sanitize only truly invalid values
        if not raw_model or raw_model.strip() == "":
            self.model = "openrouter/free"
        else:
            self.model = raw_model.strip()

        self.ollama_url = "http://localhost:11434/api/generate"
        self.use_ollama = self._check_ollama()

    def _check_ollama(self):
        try:
            response = requests.get("http://localhost:11434/api/tags", timeout=1)
            return response.status_code == 200
        except Exception:
            return False

    def analyze_issue(self, issue_title, issue_body, readme="", contributing="", code_context=""):
        prompt = f"""You are an expert open-source contributor. Provide a clear breakdown of this GitHub issue.

ISSUE TITLE: {issue_title}
ISSUE BODY: {issue_body}
README EXCERPT: {readme[:800]}
CONTRIBUTING GUIDELINES: {contributing[:500]}

Provide:
1. What the issue is asking for
2. Which files likely need changes
3. Step-by-step approach to fix it
4. Key things to watch out for"""
        return self._call_ai(prompt)

    def explain_concept(self, term, prompt):
        full_prompt = f"Explain the programming/DevOps concept '{term}' clearly: {prompt}"
        return self._call_ai(full_prompt)

    def generate_fix_diff(self, issue_title, issue_body, file_list, code_samples):
        prompt = f"""You are a skilled developer contributing to an open-source project. Study the issue and codebase carefully, then produce a targeted fix.

ISSUE TO SOLVE: {issue_title}
CONTEXT FROM README: {issue_body}

ALL FILES IN REPOSITORY:
{file_list}

SOURCE CODE OF KEY FILES:
{code_samples}

YOUR TASK:
1. Identify which file needs modification based on the issue description
2. Read the existing code carefully and understand its patterns, style, and conventions
3. Write the complete updated file content with your fix applied
4. Keep the same coding style, indentation, and conventions as the original
5. Make only the minimum changes needed to address the issue

RESPOND WITH ONLY THIS JSON (no markdown, no extra text):
{{
    "file_to_edit": "exact/path/to/file.ext",
    "new_content": "the complete file content with fix applied",
    "explanation": "An elaborate, human-like description of what was changed and why. Include a simple explanation of the core logic for beginners, as well as complex technical details about the implementation, patterns used, and why this approach was chosen. Write it as a passionate human developer explaining their contribution in a PR.",
    "key_changes": "A bullet-point summary of each specific modification made",
    "terms_used": "List any technical concepts used in the fix (e.g. event handling, CSS grid, error boundary) with one-line definitions"
}}"""
        raw_response = self._call_ai(prompt, json_mode=True)

        # Check for AI call errors
        if not raw_response or not isinstance(raw_response, str):
            return {"error": "AI returned empty or invalid response"}

        if "[ERROR]" in raw_response or "[WARNING]" in raw_response:
            print(f"AI CALL FAILED: {raw_response}")
            return {"error": raw_response}

        try:
            return self._parse_json_response(raw_response)
        except Exception as e:
            print(f"FAILED TO PARSE AI JSON: {raw_response[:500]}")
            return {"error": f"JSON Parse Error: {str(e)}", "raw_response": raw_response[:300]}

    def _parse_json_response(self, response_text):
        """Robustly extract JSON from AI response, handling markdown wrapping."""
        text = response_text.strip()

        # Try direct parse first
        try:
            return json.loads(text)
        except json.JSONDecodeError:
            pass

        # Strip markdown code fences
        patterns = [
            r"```json\s*(.*?)\s*```",
            r"```\s*(.*?)\s*```",
        ]
        for pattern in patterns:
            match = re.search(pattern, text, re.DOTALL)
            if match:
                try:
                    return json.loads(match.group(1).strip())
                except json.JSONDecodeError:
                    continue

        # Last resort: find the first { ... } block
        brace_start = text.find("{")
        brace_end = text.rfind("}")
        if brace_start != -1 and brace_end != -1 and brace_end > brace_start:
            try:
                return json.loads(text[brace_start:brace_end + 1])
            except json.JSONDecodeError:
                pass

        raise ValueError(f"Could not extract valid JSON from response: {text[:200]}")

    def _call_ai(self, prompt, json_mode=False):
        if self.use_ollama:
            return self._call_ollama(prompt)
        return self._call_openrouter(prompt, json_mode)

    def _call_ollama(self, prompt):
        try:
            payload = {"model": "llama3", "prompt": prompt, "stream": False}
            response = requests.post(self.ollama_url, json=payload, timeout=60)
            return response.json().get("response", "[ERROR] Ollama returned empty response.")
        except Exception as e:
            return f"[ERROR] Local AI Error: {str(e)}"

    def _call_openrouter(self, prompt, json_mode=False):
        if not self.api_key:
            return "[WARNING] OpenRouter API Key is missing. Set it in the SETUP tab."

        # Models to try in order (primary first, then fallbacks)
        models_to_try = [self.model]
        if self.model == "openrouter/free":
            # Add specific free models as fallbacks
            for fb in FALLBACK_MODELS:
                if fb not in models_to_try:
                    models_to_try.append(fb)

        client = openai.OpenAI(
            base_url="https://openrouter.ai/api/v1",
            api_key=self.api_key
        )

        last_error = ""
        for model_id in models_to_try:
            for attempt in range(3):
                try:
                    print(f"AI CALL: model={model_id}, attempt={attempt+1}/3, json_mode={json_mode}")
                    messages = [{"role": "user", "content": prompt}]

                    if json_mode:
                        try:
                            response = client.chat.completions.create(
                                model=model_id,
                                messages=messages,
                                response_format={"type": "json_object"},
                                timeout=90
                            )
                        except Exception:
                            response = client.chat.completions.create(
                                model=model_id,
                                messages=messages,
                                timeout=90
                            )
                    else:
                        response = client.chat.completions.create(
                            model=model_id,
                            messages=messages,
                            timeout=90
                        )

                    if response.choices and response.choices[0].message.content:
                        result = response.choices[0].message.content.strip()
                        if len(result) > 5:
                            print(f"AI SUCCESS: model={model_id}, response_len={len(result)}")
                            return result
                        else:
                            print(f"AI WARNING: got very short response ({len(result)} chars), retrying...")
                    else:
                        print(f"AI WARNING: empty response from {model_id}, attempt {attempt+1}")

                except Exception as e:
                    last_error = str(e)
                    print(f"AI ERROR: model={model_id}, attempt={attempt+1}: {last_error}")

                    if "401" in last_error or "Unauthorized" in last_error:
                        return "[ERROR] API Key is invalid. Check your OpenRouter key in SETUP."

                # Wait before retry (exponential backoff)
                import time
                wait_time = 2 * (attempt + 1)
                print(f"Waiting {wait_time}s before retry...")
                time.sleep(wait_time)

            print(f"All 3 attempts failed for {model_id}, trying next model...")

        # All models exhausted
        if "429" in last_error or "rate" in last_error.lower():
            return "[ERROR] Rate limited on all models. Wait a minute and try again."
        if "model" in last_error.lower() and "not found" in last_error.lower():
            return f"[ERROR] Model not found. Update AI_MODEL in .env."
        return f"[ERROR] AI Error: All models failed. Last error: {last_error}"

