---
title: "Local RustFS Deployment"
aliases:
  - "Run RustFS with Docker Compose"
  - "RustFS Local Lab"
tags:
  - s3
  - rustfs
  - object-storage
  - docker
  - course
---

# Local RustFS Deployment

Run a single RustFS instance on the loopback interface and verify that an uploaded object survives container recreation. The lab requires Docker with Compose, `fish`, OpenSSL, `curl` and a browser.

## Create an isolated workspace

Use a fresh directory outside the vault. The path matches the original course so that the TLS and notification examples can use the same files. If the directory already contains a lab, inspect it before proceeding. Choose a fresh path if you want a second configuration.

```fish
mkdir -p ~/s3-course/lesson-01
cd ~/s3-course/lesson-01
printf 'RUSTFS_ACCESS_KEY=lab%s\nRUSTFS_SECRET_KEY=%s\n' \
  (openssl rand -hex 8) (openssl rand -hex 24) >? .env
chmod 600 .env
```

The fish `>?` redirection refuses to overwrite existing credentials. Keep `.env` private and outside Git. These values grant administrative access to this isolated lab.

## Define the service

Save the following as `compose.yaml` in that directory. The minimal example requires neither a key management service nor a webhook receiver. The extended example under `Code_examples/s3-course/lesson-01/` includes extra services and settings.

```yaml
services:
  rustfs:
    image: rustfs/rustfs:latest
    environment:
      RUSTFS_ACCESS_KEY: ${RUSTFS_ACCESS_KEY:?set in .env}
      RUSTFS_SECRET_KEY: ${RUSTFS_SECRET_KEY:?set in .env}
      RUSTFS_VOLUMES: /data
      RUSTFS_ADDRESS: ":9000"
      RUSTFS_CONSOLE_ADDRESS: ":9001"
      RUSTFS_CONSOLE_ENABLE: "true"
    ports:
      - "127.0.0.1:9000:9000"
      - "127.0.0.1:9001:9001"
    volumes:
      - rustfs-data:/data
volumes:
  rustfs-data:
```

## Start RustFS and check both interfaces

```fish
docker compose config --quiet
docker compose up -d
docker compose ps
docker compose images
curl -i http://127.0.0.1:9000/health
printf 'Hello, object storage!\n' > hello.txt
```

Record the image ID because `latest` can change. If the connection fails, check `docker compose logs rustfs` and confirm that ports `9000` and `9001` are free. Wait for startup before retrying. An HTTP response alone does not prove that an authenticated write works.

1. Sign in to the [local Console](http://127.0.0.1:9001) using the two values in `.env`.
2. Create an ordinary, unversioned test bucket named `s3-course-lesson1`. Leave its settings unchanged for shared exercises. Experiments that change retention or access rules use separate buckets.
3. Upload `hello.txt` and download it to the working directory as `downloaded.txt`.
4. Run `cmp hello.txt downloaded.txt`. No output and exit status zero mean that the bytes match. Alternatively, compare `sha256sum hello.txt downloaded.txt`.

For signed commands, configure the [[S3_AWS_CLI_Setup|local AWS CLI profile]]. To protect connections with a certificate, see [[S3_TLS#Configure HTTPS in RustFS|TLS on RustFS]].

## Check persistence

> [!warning] This interrupts clients connected to the lab
> Run these commands only in the directory of the disposable Compose project. Adding `-v` to `down` removes its named volume and can destroy the stored objects.

```fish
docker compose down
docker compose up -d
```

Download `hello.txt` again. The named volume survives ordinary container removal. A single volume still leaves the data vulnerable to storage device failure.

**Exercise.** Create `s3-course-backup`, copy the test file into it, and verify the copy. Delete only the original test key and confirm that the copy remains readable. Explain why two buckets on the same disk do not protect against loss of that disk.
