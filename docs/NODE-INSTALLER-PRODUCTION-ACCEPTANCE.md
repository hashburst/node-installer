# HashBurst Node Installer — Production Acceptance

## Status

Production acceptance follows successful completion of the installer release
pipeline and the first authorized non-validator production observer adoption.

## Accepted installer capabilities

The production installer flow provides:

1. acquisition of an authorized signed release;
2. cryptographic release verification;
3. installation into an immutable release store;
4. validated import of authorized node-specific runtime configuration;
5. local enrollment and identity binding;
6. system service generation using the production runtime configuration;
7. health and readiness verification;
8. verified upgrade and rollback between immutable releases.

## Runtime configuration boundary

The installer does not fabricate node identity, bootnodes, checkpoints,
validator identity or network authority.

Node-specific runtime configuration is supplied by an authorized configuration
source, validated by the installer and installed atomically.

## Readiness semantics

Production readiness is completion-based.

A node undergoing full state recovery may require substantially longer than a
short synthetic service-start timeout. Deployment tooling must therefore wait
for authoritative runtime health and recovery completion rather than treating
process startup alone as readiness.

A hard operational safety timeout may be applied by deployment tooling, but it
must allow for full-state recovery observed in production.

## Security boundary

The installer does not require export of validator private keys or founder
private keys.

Release verification, runtime configuration, node identity and service
activation remain separate trust boundaries.

## Historical compatibility

Releases v2.1.2 through v2.1.6 remain immutable historical distributions and
are indexed under `archive/node-installer/`.

The production HVM release flow is a successor distribution architecture and
does not rewrite the historical release line.
