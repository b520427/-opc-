#!/bin/bash
set -euo pipefail
python3 /root/opc-review-ops/gateway.py
cat >/etc/systemd/system/opc-review-gateway.service <<'UNIT'
[Unit]
Description=HTTPS invitations for the campus frontend review
After=opc-review-harness.service network-online.target
Requires=opc-review-harness.service
[Service]
Type=simple
ExecStartPre=/usr/bin/nginx -t -c /etc/opc-team-review/gateway.conf
ExecStart=/usr/bin/nginx -c /etc/opc-team-review/gateway.conf -g "daemon off;"
ExecReload=/bin/kill -HUP $MAINPID
Restart=on-failure
RestartSec=3
[Install]
WantedBy=multi-user.target
UNIT
cat >/etc/systemd/system/opc-review-cert-renew.service <<'UNIT'
[Unit]
Description=Renew the campus review IPv4 certificate
After=network-online.target
[Service]
Type=oneshot
UMask=0077
ExecStart=/opt/opc-team-review/bin/lego run --path /etc/opc-review-acme-state --account-id opc-team-review --accept-tos --domains 121.41.207.73 --profile shortlived --http --http.webroot /www/server/nginx/html
ExecStartPost=/usr/bin/systemctl reload opc-review-gateway
UNIT
cat >/etc/systemd/system/opc-review-cert-renew.timer <<'UNIT'
[Unit]
Description=Check short-lived campus review certificate twice daily
[Timer]
OnCalendar=*-*-* 00,12:30:00
RandomizedDelaySec=1800
Persistent=yes
[Install]
WantedBy=timers.target
UNIT
systemctl daemon-reload
systemctl stop opc-review-ingress-check.service 2>/dev/null || true
systemctl enable --now opc-review-gateway.service opc-review-cert-renew.timer
systemctl is-active opc-review-gateway.service opc-review-cert-renew.timer ds-relay.service
