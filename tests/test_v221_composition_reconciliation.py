#!/usr/bin/env python3
import json
from pathlib import Path
R=Path(__file__).resolve().parents[1]
d=json.loads((R/'distribution/HASHBURST-NODE-INSTALLER-V2.2.1-COMPOSITION.json').read_text())
assert d['schema']=='hashburst-node-installer-composition-v1' and d['installer_release']=='v2.2.1' and d['base_release']=='v2.2.0'
p=d['policy']; assert p['composition_patch_only'] and not p['new_full_node_architecture'] and p['preserve_hvm'] and p['preserve_hb_files'] and p['preserve_storage_aggregator'] and not p['automatic_production_apply'] and not p['public_distribution_authorized']
c=d['components']; assert c['hvm']['release']=='v1.0.1-mainnet' and c['hvm']['action']=='PRESERVE'; assert c['tep']['release']=='v1.0.0-mainnet'; assert c['node']['release']=='v0.2.2' and c['node']['source_commit']=='2a92da168bd64a274aa5fe0bdd34c351d441c424'; assert c['ai1']['release']=='v0.1.4' and c['ai1']['source_commit']=='95092082359686efdbf9f6eed6424d49476720c9'; assert c['webapp_core']['release']=='v2.0.0'; assert c['hb_files']['action']=='PRESERVE' and c['storage_aggregator']['action']=='PRESERVE'
q=d['provisioning']; assert q['hbt_reward_signing_wallet']['state']=='EXISTS'; assert q['tep_identity_address']['state']=='EXISTS_CANONICALLY_IN_TEP_V1'; assert q['cryptomining_account']['state']=='MISSING_CANONICAL_PROVISIONING_CONTRACT'; assert q['worker_api_credential_binding']['state']=='MISSING_CANONICAL_PROVISIONING_CONTRACT'; assert q['multi_coin_payout_addresses']['coins']==['DOGE','LTC','XMR','RVN','BTC','BCH','DASH','ETC']
h=(R/'bin/hb-hvm-release').read_text(); assert 'TAG="v1.0.1-mainnet"' in h and 'SOURCE_COMMIT_EXPECTED="95c1317d5095221b1f0609dac54484c129f513e3"' in h
for x in ['hbfiles','aggregator/hb_aggregator.py','bin/hb-node-wallet-bootstrap','bin/hb-tep-onboard','distribution/HASHBURST-COMPONENT-RELEASE-MANIFEST.json','distribution/HASHBURST-ECOSYSTEM-RELEASE-INDEX.json','distribution/HASHBURST-FINAL-ECOSYSTEM-ACCEPTANCE.json']: assert (R/x).exists(), x
lock=json.loads((R/'distribution/v221-artifact-lock.json').read_text())
n=next(a for a in lock['assets'] if a['repository']=='hashburst/node')
assert n['source_commit']==c['node']['source_commit'] and n['sha256']==c['node']['archive_sha256']=='1d2a382b8ddaedd18cdd0455dfc10e8ce2fa22ded7aead3a364431e41306c836'
assert any(a['repository']=='hashburst/HashburstMiner' and a['state']=='signed_release_published' and a['sha256']==c['hm1']['archive_sha256'] for a in lock['assets'])
assert n['state']=='signed_release_published' and c['node']['state']=='SIGNED_RELEASE_BOUND' and lock['activation_authorized'] is False
print('NODE_INSTALLER_V221_COMPOSITION_RECONCILIATION=PASS')
