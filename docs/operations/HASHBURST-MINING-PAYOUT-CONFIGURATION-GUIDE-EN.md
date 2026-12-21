# HashBurst — Mining & Payout Configuration

**Status:** Candidate operational supplement; unpublished capabilities explicitly identified.

## 1. Worker and pool boundary

Use an authorized unique worker and the existing verified pool/subaccount mapping. Preserve existing payout destinations and wallet references (including ordered multi-wallet entries). Never disclose API keys, pool secrets, seed phrases or binding material in logs or source control. The provider's authorized evidence, not an inventory or local fixture, establishes account control.

## 2. Runtime and AI advisory

The HM1 Foundation runtime can authenticate telemetry and apply a signed, authorized configuration transaction with acknowledgement and rollback; an AI1 shadow recommendation is advisory only. Preserve RainbowMiner compatibility where required and keep automatic production apply disabled. Real isolated runtime acceptance is not evidence of productive mining, shares or payouts.

## 3. Approval and verification

Before any production canary verify host, scope, worker, account, pool, algorithm, provider authorization and unchanged non-custodial payout destinations. Reject expired, replayed or unauthorized intent. Verify health, authenticated acknowledgement and recovery. No fund transfer or payout change is part of an installer test; missing authorization means stop.
