import argparse
import codecs
import json
import os
from pathlib import Path
import subprocess
import sys
import threading
import time
import uuid
from .client import Bridge, LabSession


def monitor(bridge, sid, command):
    if command and command[0] == "--":
        command = command[1:]
    if not command:
        raise ValueError("Provide a command after --")
    process = subprocess.Popen(command, stdout=subprocess.PIPE, stderr=subprocess.PIPE, bufsize=0)
    import psutil
    created = psutil.Process(process.pid).create_time()
    try:
        parent=psutil.Process(process.pid).parent()
        parent_info={'parent_pid':parent.pid,'parent_create_time':parent.create_time()} if parent else {}
    except (psutil.NoSuchProcess,psutil.AccessDenied):
        parent_info={}
    rid = f"{process.pid}-{created}"
    started = time.monotonic()
    heartbeat_stop = threading.Event()
    capture_errors = []
    def heartbeat():
        while not heartbeat_stop.wait(20):
            bridge.emit(sid, "session.heartbeat", {})
    heartbeat_thread = threading.Thread(target=heartbeat, daemon=True)
    heartbeat_thread.start()
    bridge.emit(sid, "process.started", dict(process_record_id=rid, pid=process.pid, create_time=created, process_name=Path(command[0]).name, working_dir=os.getcwd(), sanitized_cmdline=subprocess.list2cmdline(command),**parent_info))
    def copy(stream, name, destination):
        decoder = codecs.getincrementaldecoder("utf-8")(errors="replace")
        pending = ""
        packet = ""
        failed = False
        def send(message):
            nonlocal failed
            if failed:
                return
            try:
                bridge.emit(sid, "log.received", dict(process_record_id=rid, stream=name, severity="error" if name == "stderr" else "info", message=message))
            except Exception as exc:
                failed = True
                capture_errors.append(f"{name}: {type(exc).__name__}: {exc}")
        while True:
            chunk = stream.read(4096)
            if not chunk:
                message = decoder.decode(b"", final=True)
            else:
                message = decoder.decode(chunk)
            destination.write(message)
            destination.flush()
            pending += message
            while "\n" in pending:
                line, pending = pending.split("\n", 1)
                line += "\n"
                if packet and len(packet) + len(line) > 4000:
                    send(packet); packet = ""
                while len(line) > 4000:
                    send(line[:4000]); line = line[4000:]
                packet += line
            if len(pending) > 4000:
                send(packet + pending[:4000]); packet = ""; pending = pending[4000:]
            if packet:
                send(packet); packet = ""
            if not chunk:
                if pending:
                    send(pending)
                break
    threads = [threading.Thread(target=copy, args=(process.stdout, "stdout", sys.stdout)), threading.Thread(target=copy, args=(process.stderr, "stderr", sys.stderr))]
    for thread in threads:
        thread.start()
    code = process.wait()
    heartbeat_stop.set()
    heartbeat_thread.join(timeout=3)
    for thread in threads:
        thread.join()
    bridge.emit(sid, "process.exited", dict(process_record_id=rid, pid=process.pid, create_time=created, exit_code=code, duration_sec=time.monotonic() - started, status="exited"))
    if capture_errors:
        raise RuntimeError("Process exited with code " + str(code) + "; connected log capture incomplete: " + "; ".join(capture_errors))
    return code


def main():
    parser = argparse.ArgumentParser(prog="lab", description="Lab local monitoring and workspace bridge")
    parser.add_argument("--agent", choices=["codex", "antigravity", "researcher"], default="codex")
    sub = parser.add_subparsers(dest="command", required=True)
    session = sub.add_parser("session").add_subparsers(dest="action", required=True)
    start = session.add_parser("start")
    start.add_argument("--title", required=True)
    start.add_argument("--integration-test", action="store_true")
    start.add_argument("--experiment-id")
    for action in ("heartbeat", "finish", "fail"):
        item = session.add_parser(action)
        item.add_argument("--session", required=True)
        item.add_argument("--summary", default="")
    for command, action in (("event", "emit"), ("progress", "report"), ("metric", "record"), ("artifact", "register"), ("finding", "create"), ("decision", "propose")):
        item = sub.add_parser(command).add_subparsers(dest="action", required=True).add_parser(action)
        item.add_argument("--session", required=True)
        item.add_argument("--json", required=True, help="Payload JSON, or @path to a UTF-8 JSON file")
        if command == "event":
            item.add_argument("--type", required=True)
    pages = sub.add_parser("page").add_subparsers(dest="action", required=True)
    for action in ("create", "update"):
        item = pages.add_parser(action)
        item.add_argument("--session", required=True)
        item.add_argument("--json", required=True)
    sync = sub.add_parser("sync")
    sync.add_argument("action", choices=["status", "retry"])
    sub.add_parser("doctor")
    wrapper = sub.add_parser("monitor")
    wrapper.add_argument("--session", required=True)
    wrapper.add_argument("argv", nargs=argparse.REMAINDER)
    args = parser.parse_args()
    bridge = Bridge(agent=args.agent)
    if args.command == "session":
        if args.action == "start":
            s = LabSession(agent=args.agent, title=args.title, experiment_id=args.experiment_id, is_integration_test=args.integration_test).start()
            result = {"session_id": s.id}
        else:
            kind = {"heartbeat": "session.heartbeat", "finish": "session.completed", "fail": "session.failed"}[args.action]
            result = bridge.emit(args.session, kind, {} if args.action == "heartbeat" else {"summary": args.summary})
    elif args.command == "sync":
        result = bridge.sync() if args.action == "retry" else {"pending": len(list(bridge.outbox.glob("*.event.json"))), "quarantined": len(list((bridge.outbox / "quarantine").glob("*.event.json*"))), "conflicts": len(list((bridge.outbox / "conflicts").glob("*.event.json")))}
    elif args.command == "doctor":
        result = bridge.request("GET", "/api/health")
        result.pop("db_path", None)
    elif args.command == "monitor":
        return monitor(bridge, args.session, args.argv)
    else:
        raw = Path(args.json[1:]).read_text(encoding="utf-8") if args.json.startswith("@") else args.json
        kinds = {"progress": "experiment.progress", "metric": "metric.recorded", "artifact": "artifact.created", "finding": "finding.created", "decision": "decision.proposed", "page": "page.created" if args.action == "create" else "page.updated"}
        result = bridge.emit(args.session, args.type if args.command == "event" else kinds[args.command], json.loads(raw))
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (OSError, ValueError, ConnectionError) as exc:
        print(f"Lab Bridge: {exc}", file=sys.stderr)
        raise SystemExit(1)
