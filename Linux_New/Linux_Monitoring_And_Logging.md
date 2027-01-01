---
title: "Linux Monitoring and Logging"
aliases:
  - "Monitoring and Logging in Linux"
  - "Мониторинг и логирование в Linux"
tags:
  - linux
  - monitoring
  - logging
---

# Linux Monitoring and Logging

**Monitoring** tracks system health and alerts you to changes. **Logging** records individual events that can explain those changes.

Suppose a website starts responding slowly. A latency graph shows when the slowdown began. The nginx and application logs show database connection errors during that interval. On the database host, `dmesg` reports disk errors and `iostat` shows long waits for input/output (I/O). Check the storage path before changing the web server configuration.

| Evidence | Question | Example |
| --- | --- | --- |
| Metrics | How much did the system change? | Processor usage exceeded 90%, free disk space fell below 10%, or API response time doubled. |
| Logs | What happened and when? | A service started, a daemon restarted, authentication failed, access was denied, or a process crashed. |
| Traces | Where did a request spend its time? | A database call accounted for most of the request latency. |

## Diagnose an incident

These examples assume a Linux host running [[Linux_Systemd|systemd]]. Replace `host` and service names with your own. Some commands require administrative privileges or optional packages. Use the incident time to compare evidence across machines.

1. Identify the symptom. Did a service fail to start, the host slow down, a filesystem fill up, the network disappear, or users lose access?
2. Check load, processes, memory, disk space, and failed services. Press `q` to exit `top`.

   ```bash
   uptime
   top
   free -h
   df -h
   systemctl --failed
   ```

3. Read recent events, the affected service's log, and the kernel message buffer. Substitute the unit name in `journalctl -u <service>`.

   ```bash
   journalctl -xe
   journalctl -u nginx -b
   dmesg -T | tail
   ```

4. Test the likely bottleneck using the [[#Resource checks|resource checks]] below. Compare the results with normal operation.
5. Review recent package updates, configuration changes, deployments, permission changes, disk usage, and reboots. Check whether their timestamps coincide with the first symptom.

Check clocks with `timedatectl` and `date`. Synchronize hosts using the Network Time Protocol (NTP) so that search windows, event order, and alert times agree across machines.

### Check the service and its processes

```bash
systemctl status nginx
systemctl is-active nginx
systemctl is-enabled nginx
systemctl cat nginx
systemctl list-dependencies nginx
journalctl -u nginx -b
```

An enabled unit can still fail to start. Compare its current state with the unit files, dependencies, and startup errors from this boot. If it crashed, check kernel messages, configuration, required files, and port conflicts.

```bash
ps aux | grep nginx
pgrep -a nginx
pidof nginx
```

The first command may also match `grep` itself. Use `pgrep` to see command lines and `pidof` to get process IDs.

> [!warning] Restarting nginx can interrupt requests.
> Capture the failure details first. Run `systemctl restart nginx` when an interruption is acceptable, then check the service and endpoint again.

### Test availability from the client

A running process can still fail to serve requests. Test the operation the client depends on, such as an HTTP response, a database connection, an SSH connection, or a DNS lookup.

```bash
ping host
curl -I http://host
nc -zv host 22
```

`ping` checks network reachability if the host answers echo requests. `curl -I` requests HTTP headers. `nc` checks whether a TCP connection to port 22 succeeds. On the server, use `ss -tulpen` to inspect listening sockets. External monitors can repeat these checks automatically.

## Find the relevant logs

### Choose a log source

| Source | Strengths | Limitations |
| --- | --- | --- |
| Text files | Easy to read, copy, forward, and parse with standard tools | Large scans can be slow. Formats differ and extra fields may be hard to extract. |
| systemd journal | Structured entries support fast searches by field, boot, and unit | Binary files need a reader such as `journalctl`. Use `journalctl --verify` to investigate possible corruption. |

`systemd-journald` can coexist with a syslog daemon or handle local logging alone. Text files under `/var/log` depend on the distribution and logging rules.

- Debian and Ubuntu often use `/var/log/syslog` and `/var/log/auth.log`.
- Red Hat Enterprise Linux (RHEL), CentOS, Rocky Linux, and AlmaLinux often use `/var/log/messages`, `/var/log/secure`, and `/var/log/maillog`.
- Other common paths include `/var/log/kern.log`, `/var/log/cron`, `/var/log/dmesg`, and `/var/log/boot.log`.

### Query the journal

Start with the affected unit and the time window. For example, the following command returns up to 50 Docker entries at warning severity or higher.

```bash
journalctl -u docker -p warning -n 50
```

| Command | What to look for |
| --- | --- |
| `journalctl` | All accessible entries |
| `journalctl --list-boots` | Boots still present in the journal |
| `journalctl -b` and `journalctl -b -1` | Current boot and previous boot, respectively |
| `journalctl -u nginx` | Events for the nginx unit |
| `journalctl -f` and `journalctl -u nginx -f` | New events for all units or just nginx |
| `journalctl -xe` | End of the journal with explanatory catalog text where available |
| `journalctl -p err -n 50` | Last 50 errors or more severe events |
| `journalctl -n 100` | Last 100 entries |

Use `-o short` for compact output, `-o json` for processing, or `-o verbose` to find fields for the next query.

```bash
journalctl --since "10 min ago"
journalctl --since "2026-03-01 10:00:00" --until "2026-03-01 12:00:00"
journalctl _PID=1234
journalctl _UID=1000
journalctl /usr/sbin/sshd
```

Filter by process, user, or group ID (`_PID`, `_UID`, `_GID`), command name (`_COMM`), executable path (`_EXE`), unit (`_SYSTEMD_UNIT`), host (`_HOSTNAME`), or severity (`PRIORITY`).

### Read text files and kernel messages

Follow new lines with `tail -f`, read the last 100 entries with `tail -n 100`, or browse a large file with `less`. Search using `grep` and extract or transform fields with `awk` or `sed`.

```bash
tail -f /var/log/syslog
tail -n 100 /var/log/auth.log
less /var/log/messages
grep -i error /var/log/syslog
grep -i error /var/log/messages
grep sshd /var/log/auth.log
```

Check the kernel buffer for driver, disk, USB, and filesystem errors, or messages from the out-of-memory (OOM) killer.

```bash
dmesg -T | tail -n 50
```

### Review authentication and audit events

Look for repeated login failures, unexpected use of `sudo`, permission changes, new accounts, SSH errors, changed service configurations, suspicious processes, and bursts of access denials. Use `/var/log/secure` or the local SSH unit name if your distribution differs.

```bash
last
lastb
who
w
journalctl -u sshd
journalctl _COMM=sudo
grep "Failed password" /var/log/auth.log
```

`last` and `lastb` show recorded successful and failed logins. `who` and `w` show current sessions. After checking the message format, count failed password attempts by source address.

```bash
grep "Failed password" /var/log/auth.log | awk '{print $(NF-3)}' | sort | uniq -c | sort -nr
```

This assumes the address is the fourth field from the end, as in `192.0.2.4 port 54321 ssh2`. A different suffix changes which field gets counted.

For detailed auditing, configure Linux Audit rules to record system calls, file access, and user actions. When `auditd` collects these events, search login records and summarize authentication activity with the following commands.

```bash
ausearch -m USER_LOGIN
aureport -au
```

## Resource checks

### CPU and processes

```bash
top
htop
uptime
mpstat -P ALL 1
ps aux --sort=-%cpu | head
```

Use `top` or the interactive `htop` to inspect process counts, busy tasks, memory use, and blocked tasks. Compare the busiest processes with per-CPU utilization from `mpstat`. Check user time, kernel time, idle time, I/O wait, and time taken by the hypervisor (`steal`).

Linux load averages cover 1, 5, and 15 minutes. They include runnable tasks and tasks in uninterruptible sleep. If load consistently exceeds the number of available CPUs, check the run queue, disk queue, and blocked processes. High CPU utilization alone can indicate productive work.

### Memory and swap

```bash
free -h
vmstat 1
ps aux --sort=-%mem | head
```

Compare total, used, and available memory. Linux uses idle memory for the page cache, so low free memory alone tells you little. Check cache and kernel slab use, process counts, possible leaks, and limits in runtimes such as Java or Python. Search `dmesg` or `journalctl` for OOM events.

In `vmstat`, `r` counts runnable tasks, `si` and `so` show swap traffic in and out, and `wa` shows I/O wait. Sustained swap traffic alongside rising I/O wait can indicate a shortage of physical memory.

### Disk capacity and latency

```bash
df -h
df -i
iostat -xz 1
iotop
iotop -o
```

Check both disk space and inodes. A filesystem can run out of inodes while bytes remain available. If space is scarce, look for failed log rotation, excessive application logging, stale temporary files, dumps, and archives.

Compare reads and writes per second (`r/s`, `w/s`), queue length, average request time (`await`), and device busy time (`%util`). High I/O wait can accompany slow or overloaded storage, heavy swapping, or long writes. Use `iotop -o` to focus on processes actively performing I/O.

### Network and open files

```bash
ip -s link
ss -s
ss -tulpen
iftop
lsof /var/log/syslog
lsof -i :80
```

Inspect interface errors, dropped packets, traffic rates, connection counts, and socket states. `iftop` shows active addresses, traffic direction, and which hosts use the most bandwidth. `ss` covers common socket checks formerly done with `netstat`. Use `lsof` to identify a process holding a file or using port 80, or list its open files with `lsof -p 1234`.

### Replay a past incident

If `atop` recorded samples during the incident, open the corresponding daily file.

```bash
atop -r /var/log/atop/atop_20260328
```

| Row | What to check |
| --- | --- |
| `PRC` | Process and thread counts, running and sleeping tasks, zombies |
| `CPU` | User, system, idle, wait, and steal time |
| `CPL` | Load averages over 1, 5, and 15 minutes |
| `MEM` | Total and free memory, cache, buffers, slab, and dirty pages awaiting writeback |
| `SWP` | Swap capacity and use |
| `DSK` | Reads, writes, queue, utilization, and average I/O time (`avio`). High values can indicate slow or overloaded storage. |

Compare virtual and resident memory (`VSIZE`, `RSIZE`), processor share (`CPU`), disk reads and writes (`RDDSK`, `WRDSK`), status (`ST`), and exit code (`EXC`).

Use uppercase `C`, `M`, or `D` to sort by CPU, memory, or disk. In [atop on Debian Bookworm](https://manpages.debian.org/bookworm/atop/atop.1.en.html), `b` jumps to a timestamp during replay, `t` advances one sample, `y` toggles thread details, and `g` restores the generic view.

Use `sar` for live samples or historical summaries when system activity collection is enabled. The first command samples CPU usage five times at one-second intervals. The others report memory and network interface statistics.

```bash
sar -u 1 5
sar -r
sar -n DEV
```

## Configure local logging

### Route syslog messages with rsyslog

Syslog gives applications, daemons, and the kernel a common way to report events. The `rsyslog` daemon applies rules in `/etc/rsyslog.conf` and usually `/etc/rsyslog.d/`. A rule selects a message category (**facility**) and severity (**priority** in traditional selectors), then sends matching events to a file, console, socket, remote server, database, or another handler.

```conf
auth.info    /var/log/auth.log
*.warning    /var/log/warn.log
mail.*       -/var/log/mail.log
```

The first rule accepts `auth` messages at `info` or higher severity. The second accepts warnings and more severe messages from any facility. The third takes all mail messages. The leading `-` disables forcing a disk sync after each write for this destination. Buffered writes can improve throughput, but a power failure can lose recent entries.

| Facility | Source |
| --- | --- |
| `auth`, `authpriv` | Authentication and authorization |
| `cron` | Scheduled jobs |
| `kern` | Kernel |
| `mail` | Mail services |
| `daemon` | General system daemons |
| `syslog` | Internal syslog events |
| `user` | User processes |
| `local0` through `local7` | Application-defined categories |

Lower numbers mean higher severity. The levels run from `emerg` (0) through `alert`, `crit`, `err`, `warning`, `notice`, `info`, and `debug` (7).

Combine wildcards and exclusions to route messages by source. This rule includes `info` and more severe events except those from `mail` and `authpriv`. The separate `auth` facility still matches.

```conf
*.info;mail.none;authpriv.none    /var/log/messages
```

Use templates to control the record format and application-specific rules to select destinations. Validate the configuration with `rsyslogd -N1`. If it passes, restart the daemon and check its status.

```bash
systemctl restart rsyslog
systemctl status rsyslog
```

Send test messages with `logger` and check the configured destinations for the expected facility, priority, and tag.

```bash
logger "test"
logger "test message"
logger -p local0.info "application started"
logger -t myapp "custom tag message"
```

### Retain the systemd journal across boots

Services can send standard output and standard error to the journal. Applications can also use syslog, journal libraries, or `systemd-cat`.

```bash
echo "hello" | systemd-cat -t myscript
```

With `Storage=auto`, the presence of `/var/log/journal` determines whether journald uses persistent storage. Without it, entries may disappear on reboot. To enable persistence in automatic mode, create the directory and restart journald.

```bash
mkdir -p /var/log/journal
systemctl restart systemd-journald
journalctl --flush
```

Alternatively, set the following in `/etc/systemd/journald.conf` and restart journald. After the next reboot, check `journalctl --list-boots` and `journalctl -b -1` to confirm earlier events remain accessible.

```ini
[Journal]
Storage=persistent
```

Check space with `journalctl --disk-usage`. Set `SystemMaxUse` to cap persistent journal usage, `SystemKeepFree` to reserve free space, `RuntimeMaxUse` to limit volatile storage, and `MaxRetentionSec` to limit retention time.

> [!warning] Vacuuming permanently deletes archived journal files.
> Preserve records needed for investigations or audits. Choose a size or age limit. Active files still count toward reported disk usage.

```bash
journalctl --vacuum-size=1G
journalctl --vacuum-time=1years
```

### Rotate text logs with logrotate

`logrotate` limits the growth of text files under `/var/log`. A cron job or systemd timer usually runs it. The main configuration is `/etc/logrotate.conf`, and individual rules usually live under `/etc/logrotate.d/`.

```conf
/var/log/myapp/*.log {
    daily
    rotate 7
    compress
    delaycompress
    missingok
    notifempty
    create 0640 root adm
    postrotate
        systemctl reload myapp
    endscript
}
```

This policy rotates nonempty files daily, skips missing files, keeps seven archives per log, and delays compression of the latest archive until the next rotation. It creates replacement files with mode `0640` and ownership `root:adm`. Check that the service can write to them and that reloading makes it reopen its logs.

- Use `size` for a size threshold or `daily`, `weekly`, or `monthly` for a schedule.
- Wrap commands in `prerotate ... endscript` or `postrotate ... endscript`. Add `sharedscripts` to run each script once for the group when any matching log rotates.
- If the writer cannot reopen its log, `copytruncate` copies the file and truncates the original in place. Lines written between the copy and truncation can be lost.

Preview decisions without changing files.

```bash
logrotate -d /etc/logrotate.conf
```

> [!warning] Forced rotation can remove older archives and run service scripts.
> The following command applies to the entire configuration and all rules it loads.

```bash
logrotate -f /etc/logrotate.conf
```

## Monitor multiple hosts

### Centralize logs

Forwarding logs off-host preserves received records if a machine fails. A shared search service lets operators correlate events, review security and audit records, build dashboards, and trigger alerts.

Configure an rsyslog receiver and forward messages from clients. In traditional forwarding rules, `@@` selects TCP and `@` selects UDP. The following rule forwards all facilities and severities.

```conf
*.* @@logserver.example.com:514
```

The Elasticsearch, Logstash, and Kibana (ELK) stack separates storage and search, transformation, and visualization. Filebeat can ship files to the pipeline. Fluentd and Fluent Bit also collect and route events.

Normalize formats and timestamps, separate system, application, audit, and security records, and set retention periods for each. Mask passwords, tokens, keys, and personal data before writing or forwarding events.

### Collect metrics and send alerts

**Zabbix** combines a server, agents, templates, triggers, maps, graphs, and notifications. Use it to monitor CPU, memory, storage, network traffic, processes, service availability, log content, and custom metrics.

**Prometheus** collects metrics over HTTP from exporters. Choose an exporter based on what you need to observe.

| Exporter | Target |
| --- | --- |
| `node_exporter` | Host operating system |
| `mysqld_exporter` | MySQL |
| `postgres_exporter` | PostgreSQL |
| `blackbox_exporter` | HTTP, TCP, and ICMP availability probes |

**Grafana** displays time series in dashboard panels. **Alertmanager** routes notifications to Telegram, email, Slack, or webhooks.

Alert on early signs of degradation such as rising latency, HTTP 5xx responses, and retries, as well as outages. When an alert fires, compare metrics with endpoint behavior and logs from the same interval. For the slow website, repeat the request after addressing storage errors and confirm that both response time and disk latency return to normal.
