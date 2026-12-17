# EX Runtime — priority zero

Linux user service, Python 3, persistent local SQLite. No paid dependency. Sandbox handlers only.

From a checkout at `$HOME/EX-CLUB` on branch `ex-phoenix`:

```sh
python3 -m unittest discover -s runtime -p 'test_*.py' -v
install -d -m 700 "$HOME/.local/state/exir" "$HOME/.config/systemd/user"
install -m 644 runtime/exir-runtime.service "$HOME/.config/systemd/user/exir-runtime.service"
systemctl --user daemon-reload
systemctl --user enable --now exir-runtime.service
systemctl --user status exir-runtime.service
```

Stop: `systemctl --user disable --now exir-runtime.service`.

A user service requires a running user manager; operation after logout or reboot may require administrator-authorized lingering. This does not guarantee availability during host power loss. Expired in-flight leases remain uncertain for reconciliation; do not automatically replay external effects. This worker runs registered deterministic handlers, not an autonomous coding agent. No production authorization is implied.
