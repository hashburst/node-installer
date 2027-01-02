# Installer v2.2.5 | Web3 settings

Build and verify with lib.v225_release and sign with lib.v225_signer on the dedicated host. Use the same public bootstrap, observer and native TEP inputs as v2.2.4 and rebuild WebApp Core at 4dd72578b03cd68c8d21ebeaa5d9072a2bccedd4 using npm ci and npm run build. Supply dist via --personal-dist. Verify both Ed25519 signatures before staging. The existing v224 service names and site paths remain in use. A fresh activation needs a site profile bound to this release, a provisioned HVM observer and a current signed TEP registry. Staging never starts services. Keep the prior signed generation. Do not overwrite an active installation.

Mining & Payout Settings exports and imports a password-encrypted local draft. Address format checks do not prove ownership. No credentials, pool updates, payout changes or mining start are included.

## Italiano

Compilare e verificare con lib.v225_release. Firmare con lib.v225_signer sulla macchina dedicata. Mantenere bootstrap, observer e TEP della v2.2.4 e compilare la revisione Web3 indicata sopra con npm ci e npm run build. Passare dist tramite --personal-dist. Verificare le due firme Ed25519 prima della preparazione. Restano invariati servizi e percorsi v224. Per attivare servono il profilo legato alla release, l'observer HVM configurato e il registro TEP firmato e aggiornato. Conservare la generazione precedente. Non sovrascrivere installazioni attive.

La scheda Mining e pagamenti gestisce bozze locali cifrate. La verifica del formato non prova la titolarità. Nessuna modifica alle pool, alle credenziali o ai pagamenti. Il mining rimane disattivato.
