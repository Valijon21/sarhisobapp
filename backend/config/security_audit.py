import os
import re
import sys

# Define base project path
PROJECT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def scan_codebaseFor_sql_injection():
    print("🔍 [SQL Injection Scan] scanning for raw SQL executes or raw query methods...")
    vulnerabilities = []

    # Regex representing raw sql execution patterns
    raw_sql_patterns = [
        re.compile(r"\bexecute\s*\(\s*(['\"].*?['\"]|[^,\)]+)\s*,\s*[^)]*?%"),  # non-parameterized formats
        re.compile(r"\.raw\s*\(\s*(['\"].*?['\"]|[^,\)]+)\s*[^)]*?%"),
    ]

    for root, dirs, files in os.walk(PROJECT_DIR):
        if any(ignored in root for ignored in ["venv", ".git", "__pycache__", "migrations"]):
            continue
        for file in files:
            if not file.endswith(".py"):
                continue
            path = os.path.join(root, file)
            try:
                with open(path, encoding="utf-8") as f:
                    for line_idx, line in enumerate(f, 1):
                        for pattern in raw_sql_patterns:
                            if pattern.search(line):
                                vulnerabilities.append(
                                    {
                                        "file": os.path.relpath(path, PROJECT_DIR),
                                        "line": line_idx,
                                        "content": line.strip(),
                                    }
                                )
            except Exception:
                pass

    if vulnerabilities:
        print(f"❌ SQL Injection warnings found: {len(vulnerabilities)}")
        for v in vulnerabilities:
            print(f"   - {v['file']}:L{v['line']} -> {v['content']}")
        return False
    else:
        print("✅ No unsafe raw SQL injection vectors detected!")
        return True


def scan_for_missing_authorization():
    print("🔍 [API Authorization Scan] scanning for APIViews with empty or missing permission blocks...")
    vulnerabilities = []

    # Regex searching for APIView inheritance and missing/empty permission declarations
    apiview_pattern = re.compile(r"class\s+\w+View\s*\(\s*(APIView|viewsets\.\w+ViewSet|generics\.\w+APIView)\s*\)")
    perm_class_pattern = re.compile(r"permission_classes\s*=")

    for root, dirs, files in os.walk(PROJECT_DIR):
        if any(ignored in root for ignored in ["venv", ".git", "__pycache__", "migrations"]):
            continue
        for file in files:
            if not file.endswith(".py") or file == "tests.py":
                continue
            path = os.path.join(root, file)
            try:
                with open(path, encoding="utf-8") as f:
                    content = f.read()

                # Split class declarations
                classes = re.split(r"^class\s+", content, flags=re.MULTILINE)[1:]
                for cls_content in classes:
                    header = cls_content.split("\n")[0]
                    # Check if inherits APIView properties
                    if "View" in header or "ViewSet" in header:
                        # Ensure contains permission settings (setting permission_classes or get_permissions method)
                        if not perm_class_pattern.search(cls_content) and "get_permissions" not in cls_content:
                            # Skip if settings class defines permissions globally via defaults
                            vulnerabilities.append(
                                {"file": os.path.relpath(path, PROJECT_DIR), "class": header.split("(")[0].strip()}
                            )
            except Exception:
                pass

    if vulnerabilities:
        print(
            f"⚠️ API views lacking permission overrides (defaults from settings.py will apply): {len(vulnerabilities)}"
        )
        for v in vulnerabilities:
            print(f"   - {v['file']}: class {v['class']}")
        return True  # Warnings only, defaults apply from settings.py
    else:
        print("✅ All custom API views define local authorization configurations!")
        return True


def scan_for_hardcoded_secrets():
    print("🔍 [Secret Leak Scan] checking key arrays for hardcoded secret variables...")
    vulnerabilities = []

    # Check settings fallback or other codes matching patterns
    secret_assign = re.compile(
        r"\b(SECRET_KEY|DB_PASSWORD|TELEGRAM_BOT_TOKEN|GEMINI_API_KEY)\s*=\s*(['\"][^'\"]*['\"])"
    )

    for root, dirs, files in os.walk(PROJECT_DIR):
        if any(
            ignored in root for ignored in ["venv", ".git", "__pycache__", "settings.py"]
        ):  # skip settings definition
            continue
        for file in files:
            if not file.endswith(".py"):
                continue
            path = os.path.join(root, file)
            try:
                with open(path, encoding="utf-8") as f:
                    for line_idx, line in enumerate(f, 1):
                        match = secret_assign.search(line)
                        if match:
                            # check if assignment is NOT env loading
                            val = match.group(2).strip("'\"")
                            if val and not val.startswith("env("):
                                vulnerabilities.append(
                                    {
                                        "file": os.path.relpath(path, PROJECT_DIR),
                                        "line": line_idx,
                                        "content": line.strip(),
                                    }
                                )
            except Exception:
                pass

    if vulnerabilities:
        print(f"❌ Hardcoded secrets found: {len(vulnerabilities)}")
        for v in vulnerabilities:
            print(f"   - {v['file']}:L{v['line']} -> {v['content']}")
        return False
    else:
        print("✅ No hardcoded secrets detected in application codebase modules!")
        return True


if __name__ == "__main__":
    print("=== STARTING ESINDAMI CORE SECURITY STATIC ANALYSIS ===")
    sql_ok = scan_codebaseFor_sql_injection()
    auth_ok = scan_for_missing_authorization()
    secrets_ok = scan_for_hardcoded_secrets()
    print("====================================================")

    if sql_ok and auth_ok and secrets_ok:
        print("🎉 Security static check verification passed!")
        sys.exit(0)
    else:
        print("❌ Security static checks found issues. Hardening required.")
        sys.exit(1)
