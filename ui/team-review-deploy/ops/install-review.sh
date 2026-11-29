#!/bin/bash
set -euo pipefail
umask 022
ROOT=/opt/opc-team-review
STATE=/var/lib/opc-team-review
OPS=/root/opc-review-ops
ETC=/etc/opc-team-review
install -d -m 0755 "$ROOT"/{bin,runtime,site}
install -d -m 0700 "$ETC"
cd "$OPS"
echo 'dbc16aa885a5cc85001e2b8fb0d336ef909d676ef00420e6623fe19f1fa647f1  site.zip' | sha256sum -c -
echo '0757589174af863df629fab3c79d38b1934884e57270e8ae38684ab6a9e66aa9  page-harness-runtime.tgz' | sha256sum -c -
tar xzf page-harness-runtime.tgz -C "$ROOT/runtime"
unzip -q -o site.zip -d "$ROOT/site"
chmod -R a+rX,go-w "$ROOT/runtime" "$ROOT/site"
cat >"$ROOT/bin/network" <<'NET'
#!/bin/bash
set -eu
if ip netns list | grep -q '^opcreview\b'; then
  ip -n opcreview -o -4 addr show dev opcr-ns | grep -qF '10.203.17.2/30'
  exit
fi
ip netns add opcreview
ip link add opcr-host type veth peer name opcr-ns
ip link set opcr-ns netns opcreview
ip addr add 10.203.17.1/30 dev opcr-host
ip link set opcr-host up
ip -n opcreview addr add 10.203.17.2/30 dev opcr-ns
ip -n opcreview link set lo up
ip -n opcreview link set opcr-ns up
NET
chmod 755 "$ROOT/bin/network"
cat >/etc/systemd/system/opc-review-network.service <<'UNIT'
[Unit]
Description=Isolated link for team page review
After=network.target
[Service]
Type=oneshot
ExecStart=/opt/opc-team-review/bin/network
RemainAfterExit=yes
[Install]
WantedBy=multi-user.target
UNIT
cat >/etc/systemd/system/opc-review-static.service <<'UNIT'
[Unit]
Description=Campus frontend preview origin
Requires=opc-review-network.service
After=opc-review-network.service
[Service]
User=opc-review
Group=opc-review
NetworkNamespacePath=/run/netns/opcreview
WorkingDirectory=/opt/opc-team-review/site
ExecStart=/usr/bin/python3 -m http.server 18791 --bind 127.0.0.1
Restart=on-failure
ProtectSystem=strict
ProtectHome=yes
NoNewPrivileges=yes
PrivateTmp=yes
[Install]
WantedBy=multi-user.target
UNIT
cat >/etc/systemd/system/opc-review-harness.service <<'UNIT'
[Unit]
Description=Campus frontend team annotations
Requires=opc-review-static.service
After=opc-review-static.service
[Service]
User=opc-review
Group=opc-review
NetworkNamespacePath=/run/netns/opcreview
WorkingDirectory=/var/lib/opc-team-review
Environment=HOME=/var/lib/opc-team-review
Environment=NODE_ENV=production
ExecStart=/opt/opc-team-review/node/bin/node /opt/opc-team-review/runtime/node_modules/page-harness/dist/cli.js http://127.0.0.1:18791 --project /var/lib/opc-team-review --lang zh --no-agent --share --public-host 121.41.207.73 --public-scheme https --port 17990 --control-port 17991
Restart=on-failure
RestartSec=2
UMask=0077
ProtectSystem=strict
ReadWritePaths=/var/lib/opc-team-review
ProtectHome=yes
NoNewPrivileges=yes
PrivateTmp=yes
StandardOutput=null
StandardError=null
[Install]
WantedBy=multi-user.target
UNIT
systemctl daemon-reload
systemctl enable --now opc-review-network opc-review-static opc-review-harness
for i in $(seq 1 20); do
  if test -s "$STATE/.page-harness/team.json" && ip netns exec opcreview curl -fsS --max-time 2 http://127.0.0.1:18791/ -o /dev/null; then break; fi
  sleep 1
done
test -s "$STATE/.page-harness/team.json"
systemctl is-active opc-review-network opc-review-static opc-review-harness
