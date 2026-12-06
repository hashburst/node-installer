# HashBurst Node Installer v2.2.0

## Release status

v2.2.0 is the successor production distribution to the historical v2.1.x Node
Installer line.

The release incorporates the production installer architecture accepted after
the NIP2-NIP8 implementation sequence, production activation compatibility,
authorized activation sandbox and first non-validator production adoption.

## Major changes

### Verified release consumption

The installer consumes published HashBurst releases through an explicit
verification boundary before installation.

### Immutable release storage

Verified releases are installed into version-specific immutable release
locations so lifecycle operations can identify the exact runtime being used.

### Authorized runtime configuration

Node-specific runtime configuration is supplied by an authorized source,
validated and installed atomically.

The installer does not fabricate network identity, bootnodes, checkpoints or
validator authority.

### Local enrollment

Enrollment binds local installer state to the node identity without exporting
founder or validator private keys.

### Production service integration

Generated system service configuration invokes the production runtime with the
validated runtime configuration.

### Health and readiness

Production acceptance uses authoritative runtime health.

Readiness is completion-based because full-state recovery can require
substantially longer than initial process startup.

### Upgrade and rollback

Lifecycle operations move between previously verified immutable releases and
preserve release verification boundaries during rollback.

## Historical compatibility

v2.1.2 through v2.1.6 remain immutable historical releases.

v2.1.6 remains the final release of the preceding broad installer distribution
and is not retroactively renamed or redefined by v2.2.0.

## Production acceptance evidence

The first authorized non-validator production adoption successfully bound the
published production runtime, retained the authorized node configuration and
identity, completed full-state recovery and reached authoritative healthy
network state.

The production acceptance process did not require founder private-key use,
validator private-key export or validator deployment.

## Distribution

Release artifacts must be published through the GitHub release corresponding to
the v2.2.0 tag.

Operators should verify the published manifest, provenance and SHA-256
checksums before installation.
