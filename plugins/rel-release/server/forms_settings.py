import base64
import json
import os
from pathlib import Path
import re
import secrets
import subprocess
import sys
import tempfile
from time import monotonic
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parent
URI = "ui://rel-jira-forms/configure.html"
MIME = "text/html;profile=mcp-app"
UI = {"visibility": ["app"]}
RESOURCE = {"uri": URI, "mimeType": MIME,
            "_meta": {"ui": {"csp": {"connectDomains": [], "resourceDomains": []}}}}
EMAIL = re.compile(r"[^@\s:]+@[^@\s:]+\.[^@\s:]+")
SESSIONS = {}
STRING = {"type": "string"}

class SettingsError(Exception):
    pass

def tool(name, title, fields=None, output=None, ui=None):
    fields = fields or {}
    spec = {
        "name": name, "title": title, "description": title,
        "inputSchema": {"type": "object", "properties": fields,
                        "required": list(fields), "additionalProperties": False},
        "_meta": {"ui": ui or UI},
    }
    if output is not None:
        spec["outputSchema"] = {"type": "object", "properties": output, "required": list(output)}
    return spec

TOOLS = [
    tool("settings_read", "读取 Jira Forms 设置",
         output={"schema": {"type": "object"}, "values": {"type": "object"}, "layout": {"type": "array"}}),
    tool("settings_update", "保存 Atlassian 邮箱", {"set": {"type": "object"}}, {"values": {"type": "object"}}),
    tool("configure_jira_forms", "配置 Jira Forms", ui={**UI, "resourceUri": URI}),
    tool("begin_jira_forms", "准备验证 Jira Forms"),
    tool("save_jira_forms", "验证并保存 Jira Forms",
         {"id": STRING, "wrapped": STRING, "iv": STRING, "ciphertext": STRING}),
]

def email_path():
    return Path(os.environ["LOCALAPPDATA"]) / "RelRelease" / "forms-email.txt"

def configured_email():
    path = Path(tempfile.gettempdir()) / "codex-rel-forms-credential.clixml"
    try:
        root = ET.parse(path).getroot()
    except (OSError, ET.ParseError):
        return ""
    user = root.find(".//{*}S[@N='UserName']")
    password = root.find(".//{*}SS[@N='Password']")
    if user is None or password is None or not password.text:
        return ""
    return user.text or ""

def selected_email():
    path = email_path()
    return path.read_text(encoding="utf-8").strip() if path.is_file() else configured_email()

def read_settings():
    email = selected_email()
    configured = bool(email and email.casefold() == configured_email().casefold())
    return {
        "schema": {"type": "object", "properties": {"email": {
            "type": "string", "title": "Atlassian 邮箱", "description": "更换邮箱后，请为新账号配置 API Token。"
        }}},
        "values": {"email": email},
        "layout": [{"kind": "group", "title": "Jira Forms", "items": [
            {"kind": "property", "property": "email"},
            {"kind": "tool", "tool": "configure_jira_forms",
             "description": "已配置" if configured else "未配置"},
        ]}],
    }

def update_settings(changes):
    if not isinstance(changes, dict) or set(changes) != {"email"}:
        raise SettingsError("设置仅接受 Atlassian 邮箱。")
    raw = changes["email"]
    if not isinstance(raw, str):
        raise SettingsError("请输入有效的 Atlassian 邮箱。")
    email = raw.strip()
    if len(email) > 254 or (email and not EMAIL.fullmatch(email)):
        raise SettingsError("请输入有效的 Atlassian 邮箱。")
    path = email_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    stage = path.with_name(f"{path.name}.{secrets.token_hex(8)}.tmp")
    try:
        stage.write_text(email, encoding="utf-8")
        stage.replace(path)
    finally:
        stage.unlink(missing_ok=True)
    return {"values": {"email": email}}

def crypto():
    try:
        from cryptography.hazmat.primitives import hashes, serialization
        from cryptography.hazmat.primitives.asymmetric import padding, rsa
        from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    except ImportError:
        raise SettingsError("请先在本机运行 python -m pip install cryptography，再重新打开插件详情。") from None
    return hashes, serialization, padding, rsa, AESGCM

def begin():
    email = selected_email()
    if not EMAIL.fullmatch(email):
        raise SettingsError("请先在插件设置保存 Atlassian 邮箱。")
    _, serialization, _, rsa, _ = crypto()
    now = monotonic()
    for key, session in list(SESSIONS.items()):
        if session[0] <= now:
            del SESSIONS[key]
    if len(SESSIONS) >= 8:
        raise SettingsError("配置窗口过多，请稍后再试。")
    private = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    public = private.public_key().public_bytes(serialization.Encoding.DER,
                                               serialization.PublicFormat.SubjectPublicKeyInfo)
    identifier = secrets.token_urlsafe(24)
    SESSIONS[identifier] = (now + 180, email, private)
    return {"id": identifier, "public_key": base64.b64encode(public).decode("ascii")}

def run_validation(email, token):
    if os.name != "nt":
        raise SettingsError("Jira Forms 配置需要 Windows。")
    script = ROOT.parent / "skills/configure-jira-forms/scripts/configure-jira-forms.ps1"
    result = subprocess.run(
        ["powershell.exe", "-NoProfile", "-NonInteractive", "-File", str(script), "-FromStdin"],
        input=json.dumps({"email": email, "token": token}), text=True, encoding="utf-8",
        stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, timeout=45,
        creationflags=subprocess.CREATE_NO_WINDOW,
    )
    if result.returncode:
        message = result.stdout.strip()
        # Only the script's fixed status messages or HTTP codes may reach the UI.
        if re.fullmatch(r"(?:无法读取 REL 项目表单（HTTP [\d /]+）。请检查 Token 及 REL 项目访问权限。|"
                        r"无法连接 Atlassian Forms API。请检查网络或代理设置。|"
                        r"REL 项目未返回唯一且有效的 Create Routine Release Form。|"
                        r"正式模板已验证，但本机凭据保存失败。)", message):
            raise SettingsError(message)
        raise SettingsError("Jira Forms 验证或保存失败，请检查本机 PowerShell 和 Token。")

def save(args):
    identifier = args["id"]
    if not isinstance(identifier, str) or len(identifier) > 64:
        raise SettingsError("配置会话无效，请重新打开。")
    session = SESSIONS.pop(identifier, None)
    if not session or session[0] <= monotonic():
        raise SettingsError("配置会话已使用或过期，请重试。")
    _, email, private = session
    if email != selected_email():
        raise SettingsError("所选邮箱已更改，请重新打开配置。")
    hashes, _, padding, _, aesgcm = crypto()
    try:
        values = []
        for key, limit in (("wrapped", 350), ("iv", 16), ("ciphertext", 5500)):
            value = args[key]
            if not isinstance(value, str) or len(value) > limit:
                raise ValueError()
            values.append(base64.b64decode(value, validate=True))
        wrapped, iv, ciphertext = values
        if len(wrapped) != 256 or len(iv) != 12:
            raise ValueError()
        key = private.decrypt(wrapped, padding.OAEP(padding.MGF1(hashes.SHA256()), hashes.SHA256(), None))
        if len(key) != 32:
            raise ValueError()
        token = aesgcm(key).decrypt(iv, ciphertext, identifier.encode()).decode("utf-8")
        if not re.fullmatch(r"[!-~]{1,4096}", token):
            raise ValueError()
    except Exception:
        raise SettingsError("无法验证加密提交，请重新输入 Token。") from None
    run_validation(email, token)
    return {"saved": True}

def invoke(name, args):
    spec = next((item for item in TOOLS if item["name"] == name), None)
    if not spec or not isinstance(args, dict) or set(args) != set(spec["inputSchema"]["required"]):
        raise SettingsError("Jira Forms 设置请求无效。")
    if name == "settings_read":
        return read_settings()
    if name == "settings_update":
        return update_settings(args["set"])
    if name == "configure_jira_forms":
        return {"email": selected_email()}
    if name == "begin_jira_forms":
        return begin()
    return save(args)

def handle(message):
    if "id" not in message:
        return None
    reply = {"jsonrpc": "2.0", "id": message["id"]}
    params = message.get("params", {})
    method = message.get("method")
    if method == "initialize":
        version = params.get("protocolVersion")
        result = {"protocolVersion": version if version in {"2024-11-05", "2025-03-26", "2025-06-18", "2025-11-25"} else "2025-11-25",
                  "serverInfo": {"name": "rel-jira-forms", "version": "0.2.4"},
                  "capabilities": {"tools": {}, "resources": {}, "experimental": {
                      "openai/settings": {"readTool": "settings_read", "updateTool": "settings_update"},
                      "io.modelcontextprotocol/ui": {}}}}
    elif method == "ping":
        result = {}
    elif method == "tools/list":
        result = {"tools": TOOLS}
    elif method == "resources/list":
        result = {"resources": [{**RESOURCE, "name": "配置 Jira Forms"}]}
    elif method == "resources/read" and params.get("uri") == URI:
        result = {"contents": [{**RESOURCE, "text": (ROOT / "forms_settings.html").read_text(encoding="utf-8")}]}
    elif method == "tools/call":
        try:
            value = invoke(params.get("name"), params.get("arguments", {}))
            result = {"structuredContent": value, "content": [
                {"type": "text", "text": json.dumps(value, ensure_ascii=False)}]}
        except SettingsError as error:
            result = {"isError": True, "content": [{"type": "text", "text": str(error)}]}
        except (OSError, KeyError, ValueError, subprocess.SubprocessError):
            result = {"isError": True, "content": [{"type": "text", "text": "本机 Jira Forms 配置无法完成。"}]}
    else:
        return {**reply, "error": {"code": -32601, "message": "Method not found"}}
    return {**reply, "result": result}

if __name__ == "__main__":
    if os.name == "nt":
        # A long-lived working directory would block cache rotation on Windows.
        os.chdir(Path.home())
    sys.stdin.reconfigure(encoding="utf-8")
    sys.stdout.reconfigure(encoding="utf-8")
    for line in sys.stdin:
        try:
            reply = handle(json.loads(line))
        except (ValueError, TypeError, AttributeError, KeyError):
            reply = {"jsonrpc": "2.0", "id": None, "error": {"code": -32600, "message": "Invalid request"}}
        if reply is not None:
            print(json.dumps(reply, ensure_ascii=False), flush=True)
