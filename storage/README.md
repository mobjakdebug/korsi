# Korsi Storage

The [Storage icon](../assets/icons/apps/storage.svg) establishes the application identity. Korsi 0.2 has no storage scanner, cleaner or partition manager. Any future maintenance action needs an explicit scope, a preview of affected files and a recovery plan.

The Rust helper manages desktop profiles and dock favorites separately in [core/src/store.rs](../core/src/store.rs).
