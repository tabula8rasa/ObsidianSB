---
title: "How Podman Runs Containers"
aliases:
  - "Podman Container Lifecycle"
  - "Rootless Containers and Pods in Podman"
tags:
  - podman
  - containers
  - linux
  - architecture
---

# How Podman Runs Containers

**Podman** is a container engine that builds images, runs containers, and groups related containers into pods. On Linux, a local Podman command can start a web server and exit while the server keeps running. What keeps it alive, and how does the next command find it?

## Start a web server

Use a regular Linux account configured for rootless Podman, with `curl` installed and local port `8080` free. Run all commands as the same user. On macOS and Windows, Linux containers run inside a virtual machine, so the host process checks below belong inside that machine.

```bash
podman run -d --name lab-web -p 127.0.0.1:8080:80 docker.io/library/nginx:alpine
podman ps
curl -sS http://127.0.0.1:8080/ | grep '<title>'
```

The first command prints a container ID and returns control to your shell. Look for `lab-web` in the running containers and this line in the response once Nginx is ready.

```text
<title>Welcome to nginx!</title>
```

The image name includes the registry, repository, and tag. Podman pulls the image if it is missing locally. The port mapping forwards requests from the host’s loopback address on port `8080` to port `80` in the container. Other machines cannot connect through that loopback binding.

## Why the server keeps running
![[Pasted image 20261231130912.png]]

**Daemonless** means that local commands can manage containers without a central service running between commands. Several processes still take part in a launch.

1. Podman uses its `libpod` library to record the container configuration and prepare a writable layer over the image. It also arranges the network and port mapping.
2. Podman starts a monitor called `conmon`. The monitor invokes an Open Container Initiative (OCI) runtime such as `crun` or `runc` to create the container process. Linux [[Linux_Namespaces_unshare|namespaces]] determine which resources the process sees. [[cgroups|Control groups]] account for resource use and enforce configured limits.
3. With `-d`, the Podman command detaches. Linux continues to schedule Nginx like any other process. `conmon` handles its output and records its exit status when it finishes.

Find the main process on the host and check the request that Nginx received.

```bash
web_pid=$(podman inspect --format '{{.State.Pid}}' lab-web)
ps -o pid,user,args -p "$web_pid"
podman logs --tail 5 lab-web
```

The process list should show the Nginx master process. The access log should include `GET /`. A new Podman command can look up `lab-web` because Podman saves the container’s identity and configuration in local storage.

## What root means inside the container

**Rootless** describes the privileges of the account running Podman. It answers a separate question from whether a central daemon is involved.

```bash
id -u
podman exec lab-web id -u
podman exec lab-web cat /proc/self/uid_map
```

With the default rootless mapping and this image, the first command prints your host user ID (UID) and the second prints `0`. For a host account with UID `1000`, the first line of the mapping typically reads as follows.

```text
         0       1000          1
```

Read the columns as the first UID inside the namespace, the first corresponding UID outside it, and the number of IDs in the range. This row maps exactly one ID. Container root acts as user `1000` on the host. Additional ranges usually come from subordinate IDs configured in `/etc/subuid` and `/etc/subgid`.

This explains why a process running as root inside the container can still get `Permission denied` on a host directory. Check the mapped user’s access first. Switching to `sudo podman` also switches to root’s separate container storage, so `lab-web` will usually disappear from the listing.

## What survives a stop

Give the container a file that the image does not contain, then stop it.

```bash
podman exec lab-web sh -c 'echo ready > /usr/share/nginx/html/status.txt'
podman stop lab-web
podman ps -a --filter name=lab-web
```

The container now appears as exited. Its process is gone, but the writable layer still holds `status.txt`. Start the same container again and request the file once Nginx is ready.

```bash
podman start lab-web
curl -fsS http://127.0.0.1:8080/status.txt
```

The response is `ready`. **Use `start` to reuse a container and `run` to create a new one.** A new container from the same image gets its own writable layer. Put data that must survive container removal in a named volume or a host directory.

## How a pod changes localhost

A **pod** groups containers that can share Linux namespaces. By default, Podman creates an infrastructure container to hold the shared namespaces. The network namespace gives the group one loopback interface and one set of ports.

Create a second web server in a pod and send a request from a temporary client in the same pod.

```bash
podman pod create --name lab-pod
podman run -d --pod lab-pod --name lab-site docker.io/library/nginx:alpine
podman run --rm --pod lab-pod docker.io/library/busybox:stable \
  wget -qO- http://127.0.0.1:80/ | grep '<title>'
```

The client sees the same welcome title. This time `127.0.0.1` refers to the pod itself. The request never goes through host port `8080`. Both servers can listen on port `80` because `lab-web` and `lab-pod` have separate network namespaces.

Two servers inside the same pod would compete for the same address and port. If the host also needs access, publish a port when creating the pod, for example with `podman pod create --name lab-pod -p 127.0.0.1:8081:80`.

### Clean up the example

The following commands remove both example servers, the pod, and their writable layers, including `status.txt`. The downloaded images remain cached.

```bash
podman stop lab-web
podman rm lab-web
podman pod stop lab-pod
podman pod rm lab-pod
```

## When the server should start automatically

Detaching a process only frees the terminal. For a service that should start with your systemd user manager, describe the desired container in a **Quadlet** file. After cleanup, save this optional example as `~/.config/containers/systemd/lab-web.container` on a Linux system with Quadlet and cgroup v2.

```ini
[Container]
Image=docker.io/library/nginx:alpine
PublishPort=127.0.0.1:8080:80

[Service]
Restart=on-failure

[Install]
WantedBy=default.target
```

Reload the user manager so the Quadlet generator creates `lab-web.service`, then start it for the current session.

```bash
systemctl --user daemon-reload
systemctl --user start lab-web.service
systemctl --user status lab-web.service
```

Expect an active service and the original welcome page on port `8080`. The unit creates a fresh container from the image, so the earlier `status.txt` is absent. The `[Install]` section connects the service to future starts of the user manager. Starting at boot before the user logs in generally requires lingering for that account.

To undo this optional setup, stop the service with `systemctl --user stop lab-web.service`, remove the example Quadlet file, and run `systemctl --user daemon-reload` again.

## How Podman compares with Docker Engine

| Question | Podman on Linux | Docker Engine on Linux |
| --- | --- | --- |
| Who handles a local command? | The command uses `libpod` directly. | The client sends a request to the `dockerd` daemon. |
| Can it run rootless? | A regular account runs Podman and owns its storage. | Rootless mode runs the daemon and containers under a regular account. |
| How do containers communicate? | Containers in a default pod share loopback. Separate containers can also use a network. | Services on a typical Compose network reach each other by service name. Each has its own loopback. |
| What runs a Compose file? | `podman compose` delegates to an external Compose provider. | `docker compose` uses the Docker Compose plugin. |

The Nginx image works with both engines. When moving an application, check how its services find each other and whether its tools expect a Docker socket. Podman offers a Docker-compatible API through `podman system service`. Test the operations your tools use before relying on that compatibility.

## Sources

- [Podman architecture and rootless mode](https://docs.podman.io/en/latest/markdown/podman.1.html), [container launch options](https://docs.podman.io/en/latest/markdown/podman-run.1.html), and [the conmon process monitor](https://github.com/containers/conmon)
- [Pod namespaces and port publishing](https://docs.podman.io/en/latest/markdown/podman-pod-create.1.html) and [Quadlet units](https://docs.podman.io/en/latest/markdown/podman-systemd.unit.5.html)
- [Podman Compose providers](https://docs.podman.io/en/latest/markdown/podman-compose.1.html), [Podman API service](https://docs.podman.io/en/latest/markdown/podman-system-service.1.html), and [Docker rootless mode](https://docs.docker.com/engine/security/rootless/)
