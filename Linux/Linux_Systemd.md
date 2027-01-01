---
title: "Managing Linux Services with systemd"
aliases:
  - "systemd Units and Dependencies"
  - "Linux Service Management"
tags:
  - linux
  - systemd
---

# Managing Linux Services with systemd

**systemd** is a Linux initialization system and service manager. On systems that use it as the system manager, it runs with process ID (PID) 1 and brings up user space by activating services, mounts, sockets, and other **units**.

Suppose `my.service` needs PostgreSQL. Two separate questions determine how to write its unit file. Should starting the application also start PostgreSQL? Should the application wait for PostgreSQL to finish starting?

## Read a service unit

A unit is an object that systemd manages. A unit file declares the object's dependencies and behavior. Packages commonly install system units in `/usr/lib/systemd/system/`. Administrators can add local units and overrides in `/etc/systemd/system/`.

Consider this example of `my.service`.

```ini
[Unit]
Description=My App
After=network.target
Requires=postgresql.service

[Service]
Type=simple
ExecStart=/usr/bin/myapp
Restart=on-failure
User=myapp

[Install]
WantedBy=multi-user.target
```

- **`[Unit]`** identifies My App and declares its dependencies and ordering constraints.
- **`[Service]`** describes how to run and stop the service. Here, systemd starts `/usr/bin/myapp` as user `myapp`, tracks it as the main process, and restarts it on failure.
- **`[Install]`** tells `systemctl enable` how to connect the service to other units. Here, enabling the service normally creates a symbolic link in `multi-user.target.wants/`. Starting `multi-user.target` then pulls in the application.

Other unit types have their own sections, such as `[Timer]` and `[Mount]`.

### Dependencies and startup order

Traditional SysVinit setups often ran startup scripts in sequence. systemd builds a dependency graph and can start independent units in parallel. The directives below describe what happens when starting unit A.

| Directive in A | Effect on B |
| --- | --- |
| `Wants=B` | Request that B start too. A can still start if B fails. |
| `Requires=B` | Request that B start too. If A also has `After=B` and B fails to start, A does not start. Explicitly stopping B also stops A. |
| `After=B` | When both start, wait for B's startup job to finish before starting A. |
| `Before=B` | When both start, finish A's startup job before starting B. |

In the example, `Requires=postgresql.service` pulls in PostgreSQL. The two services can still start in parallel. To wait for the database service's startup job, include both units on the ordering line.

```ini
After=network.target postgresql.service
```

> [!warning] Startup order and readiness
> `After=network.target` only orders jobs when both units participate. It neither requests the target nor guarantees a usable network. Likewise, waiting for a service's startup job only guarantees the startup milestone defined by its service type.

## Choose a service type

The `Type=` setting determines when systemd considers startup complete. This affects when units ordered after the service can proceed.

| Type | Startup milestone and use case |
| --- | --- |
| `simple` | systemd has forked the main process, which may still be preparing to execute the program. This is the usual default for a foreground daemon with `ExecStart=` and no `BusName=`. |
| `exec` | The program has successfully executed through `execve()`. Useful for long-running foreground services because a missing executable, missing execute permission, or nonexistent `User=` can fail the start job. |
| `forking` | A traditional daemon forks and its parent exits, leaving the child running in the background. Use `PIDFile=` to help identify the main process. Prefer `simple` or `notify` when the daemon supports them. |
| `oneshot` | A one-time task, such as a setup script, has finished successfully. Multiple `ExecStart=` commands can run in sequence. Use `RemainAfterExit=yes` to keep the unit active after completion. |
| `dbus` | The service has acquired the name specified by `BusName=` on the system D-Bus message bus. |
| `notify` | The service has explicitly signaled readiness, typically with `sd_notify()`. Use this when clients need to wait until the service can accept requests. |
| `notify-reload` | The service signals readiness as with `notify` and also reports when it begins and finishes reloading its configuration. |
| `idle` | Similar to `simple`, with execution briefly deferred to let other jobs dispatch. This reduces interleaved console output during boot. Scheduler priority stays unchanged. |

For My App, `Type=simple` assumes the executable stays in the foreground. If the binary is missing, the start command can return success before the service fails. Check the unit's status and journal to see the outcome.

## Start and inspect My App

The system manager makes decisions about units. The `systemctl` command sends requests to it via D-Bus. Other components include `systemd-journald` for logs, `systemd-networkd` for networking, `systemd-timedated` for clock settings, and `systemd-logind` for login sessions.

To try the example, use a host with the `myapp` account, executable, and PostgreSQL unit installed. Save the unit as `/etc/systemd/system/my.service`. Use administrative privileges for changes to the system manager.

1. Tell systemd to reread the unit files with `sudo systemctl daemon-reload`.
2. Run `sudo systemctl start my.service`. For an already running service, use `sudo systemctl restart my.service` to apply changes that require a fresh process.
3. Inspect `systemctl status my.service`. For this long-running application, look for `active (running)` and the expected main process.
4. If startup fails, read `journalctl -u my.service -n 50 --no-pager`. Follow new entries with `journalctl -u my.service -f` while reproducing the problem.
5. To start the application on subsequent boots into the multi-user target, run `sudo systemctl enable my.service`.

**Starting** a service affects its current state. **Enabling** it sets up future activation. A service can be running while disabled or stopped while enabled.

### Everyday commands

| Command | Purpose |
| --- | --- |
| `systemctl start my.service` | Start the service now. |
| `systemctl stop my.service` | Stop the service now. |
| `systemctl restart my.service` | Stop and start the service, or start it if inactive. |
| `systemctl reload my.service` | Ask the running service to reread its own configuration if it supports reloading, for example via `ExecReload=`. |
| `systemctl daemon-reload` | Reread systemd unit files and rebuild the dependency graph. |
| `systemctl enable my.service` | Install the links specified by the unit's installation settings. |
| `systemctl disable my.service` | Remove enablement links. The running process can continue. |
| `systemctl is-active my.service` | Check whether the unit is active. |
| `systemctl is-failed my.service` | Check whether the unit is in the failed state. |
| `systemctl --failed` | List failed units across the system. |
| `systemctl list-units --type=service --state=running` | List running services. |

## Diagnose failures and slow boots

### Filter service logs

systemd can route standard output (`stdout`) and standard error (`stderr`) to the journal. The journal records metadata such as the unit name, PID, user ID (UID), executable path, and host. Use `journalctl` to narrow the search by unit, time, boot, or priority.

| Command | Entries shown |
| --- | --- |
| `journalctl -u nginx` | Entries for the nginx service |
| `journalctl -u nginx -f` | Recent nginx entries followed by new ones as they arrive |
| `journalctl -b` | Current boot |
| `journalctl -b -1` | Previous boot, if retained |
| `journalctl -p err..alert` | Error, critical, and alert priorities |
| `journalctl -p err` | Error and all more severe priorities, including emergency |

For time filters and log retention, see [[Linux_Monitoring_And_Logging|Linux monitoring and logging]].

### Inspect processes and resource use

Each service has a [[Linux_cgroups|control group (cgroup)]]. This lets systemd track workers alongside the main process, report resource use, apply limits, and stop the whole group under the default kill policy.

- `systemd-cgls` shows the control group tree and its processes.
- `systemd-cgtop` shows live CPU, memory, and input/output usage by group where accounting is available.

### Trace boot delays

If a graphical session starts slowly, first measure total boot time. Then identify long-running startup jobs and check which ones delayed the graphical target.

```bash
systemd-analyze
systemd-analyze blame
systemd-analyze critical-chain
```

The first command reports kernel and user-space startup times. The second ranks units by time spent activating. The third traces time-critical ordering dependencies. A unit near the top of `blame` may have run in parallel with other work and contributed little to the delay.

## Recognize other unit types

The suffix identifies the object that systemd manages. Several types let a service start only when needed.

| Suffix | Managed object or trigger |
| --- | --- |
| `.service` | A daemon or one-time task |
| `.socket` | A socket held open by systemd so the first connection can activate a service on demand |
| `.target` | A group of units or a synchronization point during startup |
| `.device` | A device exposed through sysfs and udev |
| `.mount` | A filesystem mount point |
| `.automount` | A mount triggered by first access to a directory |
| `.swap` | A swap device or file |
| `.timer` | Scheduled activation of a unit |
| `.path` | Activation when a file appears or a directory changes |
| `.slice` | A branch in the control group hierarchy for resource management |
| `.scope` | A group of externally started processes managed together in a cgroup |

A timer can replace a cron job while sharing the same dependency, management, and logging tools as other units. Use `OnCalendar=` for a calendar schedule, `OnBootSec=` for a delay after boot, or `OnUnitActiveSec=` for an interval relative to the last activation of the triggered unit.

## Source

[Habr article on systemd (in Russian)](https://habr.com/ru/articles/942760/)
