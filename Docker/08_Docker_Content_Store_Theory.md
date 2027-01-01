---
title: "08. The containerd Content Store"
aliases:
  - "OCI Blob Storage"
tags:
  - docker
---

# 08. The containerd Content Store

Identify an object in the containerd content store by its **digest**, a hash of its bytes. A single manifest references a configuration and ordered layer blobs. Multiple images can share the same immutable blob.

## Follow an incoming blob

On the example Linux host, the content plugin uses this directory layout.

```text
/var/lib/containerd/
└── io.containerd.content.v1.content/
    ├── blobs/
    │   └── sha256/
    └── ingest/
```

During a pull, `ingest/` stages incoming data. Once the digest has been verified, the store commits the object under its hash.

```text
registry → ingest → digest verification → commit → blobs/sha256/<HASH>
```

The filename alone cannot tell you whether the bytes represent an Open Container Initiative (OCI) index, a manifest, an image configuration in JSON or a compressed layer. Use the media type in the referring descriptor to identify the object's role.

## Inspect a blob

List metadata in Docker's `moby` namespace. Select one full digest including its `sha256:` prefix. The example uses a fresh temporary directory so the redirected output has its own path.

```bash
sudo ctr -n moby content ls
```

```bash
read -r -p 'Paste the full digest: ' digest
tmpdir=$(mktemp -d) && (
  cd "$tmpdir" || exit 1
  sudo ctr -n moby content get "$digest" > blob || exit 1
  file blob
  sha256sum blob
)
```

The hexadecimal checksum should match the part after `sha256:`. The original shorthand `sudo ctr -n moby content get sha256:<digest> > /tmp/blob` uses a placeholder and overwrites that path. The `file` command can recognize JSON or compression, but several OCI object types share the same encoding.

## Where the process reads files

When an application opens `/usr/bin/python`, the layer has already been unpacked in this storage model. The [[09_Docker_Snapshotter_And_OverlayFS_Theory|snapshotter]] supplies the mountable filesystem. The content store retains the distribution bytes described by the [[05_Docker_OCI_Specifications|OCI image specification]].

---

[[00_Docker_Index|Course index]] · [[07_Docker_containerd|← 07. How Docker Uses containerd]] · [[08_Docker_Content_Store_Exercises|08. Tracing a Docker Pull Through the Content Store →]]
