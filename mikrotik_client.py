import time
import paramiko
import routeros_api
from datetime import datetime
from config import (
    MIKROTIK_HOST, MIKROTIK_API_PORT, MIKROTIK_SSH_PORT,
    MIKROTIK_USER, MIKROTIK_PASS, CAIRO_TZ, PING_TARGET,
    ALLOWED_TOGGLE_INTERFACES, SUBNET_TARGETS
)


def _ping_host(api, address, count=2):
    ping_raw = api.get_binary_resource("/").call("ping", {
        "address": address.encode(),
        "count": str(count).encode()
    })
    rtts = []
    received = 0
    for item in ping_raw:
        decoded = {k.decode(): v.decode() for k, v in item.items()}
        if "time" in decoded:
            received += 1
            val = decoded["time"].replace("ms", "")
            try:
                rtts.append(float(val))
            except ValueError:
                pass
    loss_pct = round(((count - received) / count) * 100, 1)
    avg_rtt = round(sum(rtts) / len(rtts), 2) if rtts else -1.0
    return received > 0, loss_pct, avg_rtt


def check_subnet_hosts(api):
    results = []
    for label, ip in SUBNET_TARGETS.items():
        up, loss_pct, avg_rtt = _ping_host(api, ip, count=2)
        results.append({
            "label": label,
            "ip": ip,
            "up": up,
            "loss_pct": loss_pct,
            "rtt_ms": avg_rtt
        })
    return results


def collect_status():
    pool = routeros_api.RouterOsApiPool(
        MIKROTIK_HOST,
        username=MIKROTIK_USER,
        password=MIKROTIK_PASS,
        port=MIKROTIK_API_PORT,
        plaintext_login=True
    )
    api = pool.get_api()

    try:
        res = api.get_resource("/system/resource").get()[0]
        interfaces = api.get_resource("/interface").get()

        down_interfaces = []
        iface_list = []
        for iface in interfaces:
            name = iface.get("name", "")
            running = iface.get("running") == "true"
            disabled = iface.get("disabled") == "true"
            if not disabled and not running:
                down_interfaces.append(name)
            iface_list.append({
                "name": name,
                "running": running,
                "disabled": disabled,
                "rx_mb": round(int(iface.get("rx-byte", 0)) / (1024 * 1024), 2),
                "tx_mb": round(int(iface.get("tx-byte", 0)) / (1024 * 1024), 2)
            })

        hotspot_count = len(api.get_resource("/ip/hotspot/active").get())
        pppoe_count = len(api.get_resource("/ppp/active").get())

        _, loss_pct, avg_rtt = _ping_host(api, PING_TARGET, count=4)
        subnet_hosts = check_subnet_hosts(api)
        down_hosts = [f"{h['label']} ({h['ip']})" for h in subnet_hosts if not h["up"]]

        return {
            "timestamp": datetime.now(CAIRO_TZ).strftime("%Y-%m-%d %H:%M:%S"),
            "cpu_load": float(res.get("cpu-load", 0)),
            "free_memory_mb": round(int(res.get("free-memory", 0)) / (1024 * 1024), 1),
            "uptime": res.get("uptime", ""),
            "hotspot_users": hotspot_count,
            "pppoe_users": pppoe_count,
            "ping_loss_pct": loss_pct,
            "avg_rtt_ms": avg_rtt,
            "down_interfaces": down_interfaces,
            "interfaces": iface_list,
            "subnet_hosts": subnet_hosts,
            "down_hosts": down_hosts
        }
    finally:
        pool.disconnect()


def run_ssh_command(command):
    ssh = paramiko.SSHClient()
    ssh.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    try:
        ssh.connect(
            MIKROTIK_HOST,
            port=MIKROTIK_SSH_PORT,
            username=MIKROTIK_USER,
            password=MIKROTIK_PASS,
            timeout=10
        )
        _, stdout, stderr = ssh.exec_command(command)
        out = stdout.read().decode(errors="ignore").strip()
        err = stderr.read().decode(errors="ignore").strip()
        return out if out else err or "تم التنفيذ"
    finally:
        ssh.close()


def restart_interface_safe(iface_name):
    if iface_name not in ALLOWED_TOGGLE_INTERFACES:
        return False, f"الواجهة {iface_name} غير مدرجة في قائمة الواجهات المسموح بإعادة تشغيلها."
    run_ssh_command(f"/interface disable [find name={iface_name}]")
    time.sleep(2)
    run_ssh_command(f"/interface enable [find name={iface_name}]")
    return True, f"تمت إعادة تشغيل الواجهة {iface_name} بنجاح."
