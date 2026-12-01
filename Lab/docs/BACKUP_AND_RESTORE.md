# Backup and restore

Settings can create a consistent SQLite backup using SQLite's backup API. Files are kept under Lab/backups. Before UI restoration, Lab creates a `before-restore` recovery backup, validates the selected file with PRAGMA integrity_check, then copies it through SQLite's backup API. Agent tokens are denied restoration.

Database backups include pages, revisions, sessions, events, registry caches and academic metadata. They do not independently include attachments, snapshot directories or PDF exports. For a complete installation backup, stop Lab and copy workspace, snapshots, exports and backups to another local location chosen by the researcher. Token configuration is private and should not be mixed into a shareable research export.

Restoring a database does not modify any protected research source. Snapshot references require their matching local folders. Tests restore a generated backup into a separate QA database and verify retained page content. Whole-installation backup/restore and a snapshot/attachment consistency auditor are not yet automated.
