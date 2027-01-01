---
title: "08. Tracing a Docker Pull Through the Content Store"
aliases:
  - "Docker Pull Step by Step"
  - "Tracing docker pull nginx"
tags:
  - docker
  - containerd
  - oci
---

# 08. Tracing a Docker Pull Through the Content Store

Trace `docker pull nginx` from the registry down to individual files on a Linux host. In this experiment, **nine progress lines correspond to fourteen stored blobs and seven committed snapshots**. Use the references inside the blobs to account for the difference.

## 1. Record the pull and inspect both directories

The original experiment began after a system prune, with no other images and both directories empty. To repeat it, use a disposable Linux host or record the existing contents before pulling. You can also work through the recorded output without pulling anything.

The example assumes Docker Engine with the containerd image store, the `moby` namespace, the OverlayFS snapshotter, and a `linux/amd64` target. The commands use Bash, `jq`, and administrative access to the same containerd instance Docker uses.

```bash
BLOBS=/var/lib/containerd/io.containerd.content.v1.content/blobs/sha256
SNAPSHOTS=/var/lib/containerd/io.containerd.snapshotter.v1.overlayfs/snapshots
sudo ls "$BLOBS"
sudo ls "$SNAPSHOTS"
docker pull nginx
```

The original terminal transcript includes a stray `m` before `Digest` and escaped colons in the final two lines.

```text
Using default tag: latest
latest: Pulling from library/nginx
26c307b5e35a: Pull complete
b8b80b9bc028: Pull complete
d84ae7b21412: Pull complete
f5de6e85ac74: Pull complete
5a4222b844e8: Pull complete
3c55dc422a81: Pull complete
c0df8d325117: Pull complete
92fcf0fc2ef2: Download complete
0f03cb4db0ef: Download complete
mDigest: sha256:8541484afbc9c8a5a8a99b379568ebbc957f658583ec9448fc43104229c03cf8
Status: Downloaded newer image for nginx\:latest
docker.io/library/nginx\:latest
```

Repeat both directory listings. Each progress identifier matches the start of a filename in `blobs/sha256`. The seven `Pull complete` lines also match the number of new snapshot directories. Before reading the walkthrough, try to answer four questions.

1. Which five files have no individual progress line?
2. Why does `docker image inspect nginx` list seven different hashes in `RootFS.Layers`? Where are they stored?
3. What does `docker manifest inspect nginx` show?
4. Why do only two of its sixteen entries have local files? After identifying those two files, the index, and the nine progress lines, which two files remain?

> [!note] Reproducing the example
> The tag `latest` can move. The digests below identify the recorded pull. For a fresh pull, substitute your own digests at each step. Other platforms, cached content, and differences in attestation handling can change the counts.

## 2. Resolve the tag and read the index

The commands `docker pull nginx` and `docker pull nginx:latest` request the same tag. Docker expands `nginx` to `docker.io/library/nginx:latest`. In this pull, Docker Hub resolved the tag to an **Open Container Initiative (OCI) image index**. Its digest appears on the terminal's digest line. Find it again in Docker's local view.

```bash
docker image inspect nginx | jq '.[0].Descriptor'
```

```json
{
  "mediaType": "application/vnd.oci.image.index.v1+json",
  "digest": "sha256:8541484...",
  "size": 10229
}
```

Docker assembles the inspection result from several objects. Here, `Descriptor.digest` points to a single file containing the index JSON. Compare the local object with the registry view.

```bash
INDEX=sha256:8541484afbc9c8a5a8a99b379568ebbc957f658583ec9448fc43104229c03cf8
sudo sha256sum "$BLOBS/${INDEX#sha256:}"
sudo ctr -n moby content get "$INDEX" | jq
docker manifest inspect nginx
```

The checksum should match the filename. This is **content addressing**. Hash the original bytes, since pretty-printing JSON can change the bytes. If the tag still resolves to this index, both inspections should describe the same set of manifests.

The index has `schemaVersion: 2`, the index media type shown above, and a `manifests` array. Each entry is a **descriptor** that gives the object's type, size in bytes, digest, and optionally its platform. Here is the abbreviated entry for x86-64 Linux.

```json
{
  "mediaType": "application/vnd.oci.image.manifest.v1+json",
  "size": 2290,
  "digest": "sha256:963cfe6e...",
  "platform": {
    "architecture": "amd64",
    "os": "linux"
  }
}
```

| Object | Question it answers | Fields to follow |
| --- | --- | --- |
| Image index | Which variants does this tag offer? | `manifests[].platform` and `manifests[].digest` |
| Platform image manifest | Which files describe this specific variant? | `config.digest` and `layers[].digest` |
| Image configuration | How should the image run, and which uncompressed layers form its root filesystem? | `config.Env`, `config.Cmd`, `config.Entrypoint`, and `rootfs.diff_ids` |

This lets clients pull `nginx:latest` on both x86-64 and ARM64. Each selects its own branch of the same index. Publishers can use a single tag instead of maintaining separate public names such as `nginx-amd64:latest`, `nginx-arm64:latest`, and `nginx-armv7:latest`.

## 3. Account for sixteen descriptors and two local manifests

List the entries in index order. Include annotations to identify which image each attestation describes.

```bash
sudo ctr -n moby content get "$INDEX" |
  jq '.manifests[] | {platform, digest, annotations}'
```

The recorded index alternates between eight runnable images and eight associated attestation manifests. The table groups each pair by its position in the array, counting from one. The last column describes the recorded host.

| Entries | Linux platform | Image digest prefix | Attestation platform | Local files for this pair |
| --- | --- | --- | --- | --- |
| 1–2 | `amd64` | `963cfe6` | `unknown/unknown` | `963cfe6` and `a2a0343` |
| 3–4 | `arm/v5` | `dd8c480` | `unknown/unknown` (`dbb9ed6`) | None |
| 5–6 | `arm/v7` | `74a6` | `unknown/unknown` | None |
| 7–8 | `arm64/v8` | `8725` | `unknown/unknown` | None |
| 9–10 | `386` | — | `unknown/unknown` | None |
| 11–12 | `ppc64le` | — | `unknown/unknown` | None |
| 13–14 | `riscv64` | — | `unknown/unknown` | None |
| 15–16 | `s390x` | — | `unknown/unknown` | None |

Docker marks these attestation descriptors with `{"architecture":"unknown","os":"unknown"}` to keep runtimes from selecting them as runnable images. Attestations can document build provenance or provide a software bill of materials (SBOM). Check the annotations and referenced content before classifying an unfamiliar entry.

**A digest in the index is a reference.** The local index retains all sixteen references, even though this pull fetched just the `linux/amd64` manifest and its associated attestation manifest. The other fourteen targets stayed in the registry.

## 4. Follow the platform manifest to seven snapshots

Read the selected image manifest and list its layer descriptors in order.

```bash
MANIFEST=sha256:963cfe6e75d1c292f66589d7e190b137cf89310414c0c1c5b476dfc61a4fcd0d
sudo ctr -n moby content get "$MANIFEST" | jq
sudo ctr -n moby content get "$MANIFEST" |
  jq -r '.layers[] | [.digest, .mediaType] | @tsv'
```

The manifest has `schemaVersion: 2`, one `config` descriptor, and seven entries in `layers`. Match each layer digest to a `Pull complete` prefix in the transcript. Use the manifest's order when applying layers. Download completion order can differ.

Each of those seven blobs **already represents a filesystem layer** in its transport format, typically a compressed tar archive. The container needs a mounted root filesystem (`rootfs`). To prepare it, containerd applies the changes from each archive in turn.

```text
compressed layer blob in the content store
  → decompress the tar stream
  → apply changes to an active snapshot based on the preceding layer
  → commit the snapshot
  → use it as the parent for the next layer
```

Starting from the empty store in this example, the seven layers produced seven committed snapshots. The directory numbers below are illustrative. The snapshotter assigns local IDs.

```text
/var/lib/containerd/
├── io.containerd.content.v1.content/
│   └── blobs/sha256/                  14 immutable objects
└── io.containerd.snapshotter.v1.overlayfs/
    └── snapshots/
        ├── 1/fs
        ├── 2/fs
        ├── 3/fs
        ├── 4/fs
        ├── 5/fs
        ├── 6/fs
        └── 7/fs
```

## 5. Locate the seven DiffIDs

Compare Docker's list with the configuration referenced by the platform manifest.

```bash
docker image inspect nginx | jq '.[0].RootFS'
sudo ctr -n moby content get "$MANIFEST" | jq '.config'
CONFIG=$(sudo ctr -n moby content get "$MANIFEST" | jq -r '.config.digest')
sudo ctr -n moby content get "$CONFIG" | jq '.rootfs'
```

The configuration descriptor gives the media type `application/vnd.oci.image.config.v1+json`, a size, and the digest beginning with `5253dc86`. The configuration is the first of the two remaining files. Compare the first three entries of the two views.

```json
{
  "RootFS": {
    "Type": "layers",
    "Layers": ["sha256:6f943283...", "sha256:9df56c3b...", "sha256:4647e810..."]
  }
}
```

```json
{
  "type": "layers",
  "diff_ids": ["sha256:6f943283...", "sha256:9df56c3b...", "sha256:4647e810..."]
}
```

A **DiffID** is the digest of the uncompressed layer tar stream. Docker exposes the configuration's `rootfs.diff_ids` as `RootFS.Layers`. These values can live entirely inside the configuration JSON. You do not need seven additional files named after them.

| Representation | Example | What to inspect |
| --- | --- | --- |
| Compressed blob | `26c307b5e35a…` | SHA-256 of the downloaded bytes |
| DiffID | `6f9432833129…` | SHA-256 of the uncompressed tar stream |
| Applied changes | `snapshots/N/fs` | Files in a snapshot directory |

The following pairs come from matching the recorded platform manifest and image configuration by array position. The second layer appears sixth in the transcript.

| Position | Blob digest prefix | DiffID prefix |
| --- | --- | --- |
| 1 | `26c307b5e35a` | `6f9432833129` |
| 2 | `3c55dc422a81` | `9df56c3b59f5` |
| 3 | `d84ae7b21412` | `4647e8109078` |
| 4 | `c0df8d325117` | `ca128593f615` |
| 5 | `b8b80b9bc028` | `896b45bbcb55` |
| 6 | `f5de6e85ac74` | `df8fa2414ce6` |
| 7 | `5a4222b844e8` | `6b6d932908c0` |

Check the first pair against the local metadata. Look for the `containerd.io/uncompressed` label on the layer in the content listing.

```bash
sudo ctr -n moby content ls
```

```text
sha256:26c307...  ...  containerd.io/uncompressed=sha256:6f943283...
```

For a gzip-compressed layer, verify the two digests directly. Use the layer's position in the manifest to find the corresponding DiffID.

```bash
LAYER=sha256:26c307b5e35a59ce911f5fde5b9458120ec8734e831ea2da5649a9ad14abfd3d
sudo ctr -n moby content get "$LAYER" | sha256sum
sudo ctr -n moby content get "$LAYER" | gzip -dc | sha256sum
```

## 6. Investigate the two downloads and the last configuration

The last two progress lines showed `Download complete` for `92fcf0fc2ef2` and `0f03cb4db0ef`. The recorded inventory assigns both to the attestation branch. Verify that assignment by looking up their complete digests under `.layers[]` in the attestation manifest.

```bash
ATTEST=sha256:a2a034340090fa5be6987a96c1c1e9cd5be56157bea6d918acf9c1bbd28073c8
sudo ctr -n moby content get "$ATTEST" | jq
sudo ctr -n moby content get "$ATTEST" | jq -r '.layers[].digest' |
  while read -r digest; do
    printf '%s\n' "$digest"
    sudo ctr -n moby content get "$digest" | jq
  done
```

An attestation manifest can reference several `application/vnd.in-toto+json` blobs in its `layers` array. They stay in the content store. They supply metadata and contribute no filesystem changes to the snapshotter. Read each statement's `predicateType` to determine whether it describes provenance, an SBOM, or something else. The progress text alone cannot settle that question.

```json
{
  "_type": "...in-toto...",
  "predicateType": "...",
  "predicate": {}
}
```

Now inspect the configuration descriptor on the same branch.

```bash
sudo ctr -n moby content get "$ATTEST" | jq '.config'
ATTEST_CONFIG=$(sudo ctr -n moby content get "$ATTEST" | jq -r '.config.digest')
sudo ctr -n moby content get "$ATTEST_CONFIG" | jq
```

> [!important] Check the last file against the evidence
> The original walkthrough proposed an empty JSON object as the second unexplained file. The recorded inventory lists `13558c49…` on the attestation branch and contains no `44136fa3…`. A check against the original registry manifest by digest confirms that `.config.digest` is `sha256:13558c49b62f60255387ec75f6bb910837eadaae685973614e0bc93f30ba9111`. Its descriptor gives a size of **241 bytes** and media type `application/vnd.oci.image.config.v1+json`.

To repeat the check without the original host, use the full `ATTEST` variable from the previous step. The registry lookup pins the manifest even if `latest` has moved.

```bash
docker buildx imagetools inspect "docker.io/library/nginx@$ATTEST" --raw |
  jq '{config, statements: [.layers[] | {digest, annotations}]}'
```

The recorded manifest identifies `92fcf0fc2ef2` as an SPDX software bill of materials (`https://spdx.dev/Document`) and `0f03cb4db0ef` as build provenance (`https://slsa.dev/provenance/v0.2`) through the `in-toto.io/predicate-type` annotations.

Some OCI artifact manifests use the two bytes `{}` as their configuration. The following check gives the expected digest for those exact bytes, with no trailing newline.

```bash
printf '{}' | sha256sum
```

```text
44136fa355b3678a1146ad16f7e8649e94fb4fc21fe77e8310c060f61caaff8a  -
```

If that digest appears in your store, inspect it directly.

```bash
sudo cat /var/lib/containerd/io.containerd.content.v1.content/blobs/sha256/44136fa355b3678a1146ad16f7e8649e94fb4fc21fe77e8310c060f61caaff8a
```

```json
{}
```

## 7. Reconcile the inventory

Trace the references from the tag to both local branches.

```text
docker pull nginx → Docker Hub → docker.io/library/nginx:latest
└── 8541484…  OCI image index
    ├── 963cfe6…  linux/amd64 image manifest
    │   ├── 5253dc8…  image config
    │   │   ├── Env, Cmd, Entrypoint
    │   │   └── rootfs.diff_ids → 6f943…, 9df56…, 4647…, …
    │   └── 7 filesystem blobs → unpack and apply → 7 committed snapshots
    ├── a2a0343…  amd64 attestation manifest
    │   ├── 92fcf0…  attestation data
    │   ├── 0f03cb…  attestation data
    │   └── 13558c…  configuration (241 bytes)
    └── 14 other manifest references → targets absent locally
```

The original inventory repeated several entries. Here are the fourteen distinct filenames grouped by role. Each filename is the hexadecimal part of a SHA-256 digest.

```text
8541484afbc9c8a5a8a99b379568ebbc957f658583ec9448fc43104229c03cf8  index
963cfe6e75d1c292f66589d7e190b137cf89310414c0c1c5b476dfc61a4fcd0d  image manifest
5253dc86cc93ac6249902934655c6f7c959d8caa45a8c2ecc0b95953834d8ee8  image config
26c307b5e35a59ce911f5fde5b9458120ec8734e831ea2da5649a9ad14abfd3d  filesystem layer
b8b80b9bc028c336675d1bfb9d8fd56e379e3f1c8c6dcce69693901d9689a1b5  filesystem layer
d84ae7b21412e1d7bd1241050a967db4a0d7c24ee83ecb1f21ee231bb2e07d92  filesystem layer
f5de6e85ac74fc63dae94ac7ac121d8e3755f1743efac65eeaef983b35767b24  filesystem layer
5a4222b844e843499b76e3eb9f0088b1812e432c6965a1f50d48efc4d99cd0c9  filesystem layer
3c55dc422a8172d2ad90565ea86c2211e5d9b1c854db7ecf506ece263e0d3fe6  filesystem layer
c0df8d325117373948c15350cc4887825c8708961670514c384a9f6ba86403ae  filesystem layer
a2a034340090fa5be6987a96c1c1e9cd5be56157bea6d918acf9c1bbd28073c8  attestation manifest
92fcf0fc2ef2565e26be4fef9210478b26f4970e4c02a7f4b5b83cf8c70dd79c  attestation data
0f03cb4db0efb14ce41f038dc9feddb906a2f84ee3f5c357bbb0476373dd9f2d  attestation data
13558c49b62f60255387ec75f6bb910837eadaae685973614e0bc93f30ba9111  attestation config
```

**Check your result.** The nine progress lines cover seven filesystem layers and two attestation payloads. Add one index, two manifests, and two configurations to reach fourteen files. Only the seven filesystem layers feed the snapshotter. The fourteen remote manifest targets absent from the host form a separate count.

For another image, start from the top-level descriptor, follow the selected manifests, and annotate each local digest with the descriptor that references it. Count a shared digest only once.

## Sources

- [containerd content flow and snapshot lifecycle](https://github.com/containerd/containerd/blob/main/docs/content-flow.md)
- [OCI image format](https://github.com/opencontainers/image-spec/blob/main/spec.md), [image index](https://github.com/opencontainers/image-spec/blob/main/image-index.md), and [content descriptors](https://github.com/opencontainers/image-spec/blob/main/descriptor.md)
- [OCI image manifest](https://github.com/opencontainers/image-spec/blob/main/manifest.md) and [image configuration and DiffIDs](https://github.com/opencontainers/image-spec/blob/main/config.md)
- [Docker image attestation storage](https://docs.docker.com/build/metadata/attestations/attestation-storage/)

---

[[00_Docker_Index|Course index]] · [[08_Docker_Content_Store_Theory|← 08. The containerd Content Store]] · [[09_Docker_Snapshotter_And_OverlayFS_Theory|09. The containerd Snapshotter and OverlayFS →]]
