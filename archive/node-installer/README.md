# HashBurst Node Installer Historical Archive

This directory preserves immutable historical snapshots of the HashBurst Node
Installer distribution preceding v2.2.0.

Each version directory is materialized from its corresponding Git tag and
contains the complete historical source/distribution tree available at that
tag, excluding only a recursively inherited `archive/` directory where
applicable.

Preserved releases:

- v2.1.2
- v2.1.3
- v2.1.4
- v2.1.5
- v2.1.6

Each version contains:

- `ARCHIVE-PROVENANCE.txt`, binding the snapshot to its source tag, commit and
  Git tree;
- `ARCHIVE-MANIFEST.sha256`, containing SHA-256 checksums for every archived
  file in that version snapshot.

Historical snapshots must not be edited in place. Corrections or successor
behavior belong in later releases.
