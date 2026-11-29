"""Render the private gateway config on the server; never print generated credentials."""
import json
import os
import secrets
from pathlib import Path

ip = "121.41.207.73"
etc = Path("/etc/opc-team-review")
cert = Path("/etc/opc-review-acme-state/certificates")
if not (cert / f"{ip}.crt").is_file():
    raise SystemExit("IP certificate not ready")
state = Path("/var/lib/opc-team-review/.page-harness/team.json")
invite = json.loads(state.read_text())["invite"]
cookie_path = etc / "cookie-secret"
if not cookie_path.exists():
    cookie_path.write_text(secrets.token_urlsafe(32))
    cookie_path.chmod(0o600)
cookie = cookie_path.read_text().strip()
assert all(c.isalnum() or c in "_-" for c in invite + cookie)

www = Path("/opt/opc-team-review/gateway-www")
www.mkdir(exist_ok=True)
(www / "ready.html").write_text("""<!doctype html><html lang="zh-CN"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>加入团队评审</title>
<style>*{box-sizing:border-box}body{margin:0;background:#f2f6fa;color:#17273a;font:16px/1.6 -apple-system,BlinkMacSystemFont,"Microsoft YaHei",sans-serif}main{max-width:560px;margin:auto;padding:32px 20px}h1{font-size:28px;margin:4px 0}p{margin:8px 0 18px}a{color:#144ea0}iframe{width:100%;height:245px;background:#fff;border:1px solid #ccd7e2;border-radius:14px}a.go{display:block;background:#153d65;color:#fff;padding:12px;text-decoration:none;text-align:center;border-radius:12px;font-weight:700;margin-top:18px}.hint{color:#45596a;font-size:14px}</style>
<main><h1>加入团队评审</h1><p>第一次加入，请在下方填写大家认识的昵称并保存。</p>
<iframe title="评审个人设置" src="https://121.41.207.73:17991/__ph/ui#chat"></iframe><div class="hint">如果设置面板没有显示，<a href="https://121.41.207.73:17991/__ph/ui#chat" target="_blank" rel="noopener">在新标签打开昵称设置</a>，保存后返回。</div>
<a class="go" href="https://121.41.207.73:17990/">进入前端评审</a>
<p class="hint">在页面底部选「取点」，点要讨论的按钮，再写意见。「意见」里能看队友的回复。下次可直接打开前端。</p></main></html>""", encoding="utf-8")
common = """
  proxy_http_version 1.1;
  proxy_set_header Host $http_host;
  proxy_set_header Upgrade $http_upgrade;
  proxy_set_header Connection $review_connection;
  proxy_read_timeout 3600s;
  proxy_buffering off;
"""
grant = f'add_header Set-Cookie "opc_review_gate={cookie}; Path=/; HttpOnly; Secure; SameSite=Lax; Max-Age=2592000";'
guard = f'if ($cookie_opc_review_gate != "{cookie}") {{ return 403; }}'
join = f'if ($arg_t != "{invite}") {{ return 403; }}'
servers = []
for port in (17990, 17991):
    locations = ""
    if port == 17990:
        # The control UI restricts frame-ancestors to the reviewed app origin.
        locations = f"""
  location = /team/ready {{
    {guard}
    alias {www}/ready.html;
    default_type text/html;
  }}
"""
    if port == 17991:
        # Separate guided invitation preserves the upstream reviewer cookie on the 302.
        locations = f"""
  location = /team/join {{
    {join}
    {grant}
    add_header Referrer-Policy no-referrer always;
    proxy_redirect ~^https?://[^/]+/.*$ https://{ip}:17990/team/ready;
    {common}
    proxy_pass http://10.203.17.2:17991/__ph/join;
  }}
  location = /__ph/join {{
    {join}
    {grant}
    add_header Referrer-Policy no-referrer always;
    {common}
    proxy_pass http://10.203.17.2:17991;
  }}
"""
    servers.append(f"""
server {{
  listen {port} ssl;
  server_name {ip};
  ssl_certificate {cert}/{ip}.crt;
  ssl_certificate_key {cert}/{ip}.key;
  ssl_protocols TLSv1.2 TLSv1.3;
  server_tokens off;
  add_header Referrer-Policy no-referrer always;
  add_header Cache-Control "private, no-store" always;
  {locations}
  location / {{
    {guard}
    {common}
    proxy_pass http://10.203.17.2:{port};
  }}
}}""")
conf = etc / "gateway.conf"
conf.write_text("""user www;
worker_processes 1;
pid /run/opc-review-nginx.pid;
error_log /var/log/opc-review-gateway.log crit;
events { worker_connections 512; }
http {
lua_package_path "/www/server/nginx/lib/lua/?.lua;;";
access_log off;
map $http_upgrade $review_connection { default upgrade; '' close; }
""" + "".join(servers) + "\n}\n")
conf.chmod(0o600)
out = Path("/root/opc-review-ops/team-invite.txt")
out.write_text(f"https://{ip}:17991/team/join?t={invite}\n")
out.chmod(0o600)
