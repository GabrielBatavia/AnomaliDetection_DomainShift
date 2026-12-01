# SDK reference

Place Lab/bridge on PYTHONPATH and import `LabSession` or `Bridge` from lab_bridge. The client uses Python's standard library. The CLI monitor uses the existing Lab psutil dependency.

`LabSession(agent, title, experiment_id=None, session_id=None, is_integration_test=False, root=None, url=None)` supports context management. Enter emits started and launches a heartbeat thread; exit records completed/failed. Methods: `log(message,stream,severity,process_record_id)`, `progress(stage,processed,total,unit,condition_id)`, `record_metric(name,value,status,...)`, `register_artifact(...)`, `emit(event_type,**payload)`, `heartbeat()` and `finish(summary,failed)`.

`Bridge.emit(session_id,event_type,payload,sync=True)` atomically persists the envelope before attempting delivery. `Bridge.sync()` returns accepted, duplicate, conflict, pending, quarantined and error fields. Producer sequence counters are transactional across local CLI invocations. Schema validation happens at ingestion; invalid events are quarantined with diagnostics. Callers should report errors and inspect pending counts rather than assuming the backend accepted an event.

Reported metrics default to provisional. AUROC needs class_counts for both classes. Registered artifact paths must identify an approved root and a relative path. Existing research scripts have not been modified; future adoption requires separately authorized scientific work.
