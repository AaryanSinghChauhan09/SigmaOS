---
name: service-daemon
description: Develop and maintain SigmaOS system services — systemd units, timers, sockets, pacman hooks, tmpfiles/sysusers, .install scriptlets. Modeled on Debian maintainer-scripts and systemd packaging practice.
---

# Service & Daemon Components

Use when a component ships a daemon, timer, socket-activated service, boot-time setup, pacman hook, logind/udev rule, or installer scriptlet. Modeled on Debian's maintainer-script lifecycle (`postinst`/`prerm`/`postrm`), systemd's unit packaging rules, and Arch's `.install` + pacman-hook conventions.

## The distro pattern being copied

| Distro practice | SigmaOS equivalent |
|---|---|
| Debian `postinst`: idempotent, `set -e`-safe, debconf-aware | `.install` scriptlets + pacman hooks: idempotent, fail-safe, never break the transaction |
| Debian `deb-systemd-helper`: enable/disable via policy-rc.d | `systemctl enable --now` in scriptlets guarded for chroot/live-env |
| systemd unit rules: `Type=`, `ExecStart=` absolute paths, `Restart=` policy, hardening directives | every unit ships with `systemd-analyze verify` clean and documented restart semantics |
| `tmpfiles.d`/`sysusers.d`: declarative users, dirs, perms at boot | prefer tmpfiles/sysusers over scriptlet `mkdir`/`useradd` where possible |
| Debian logrotate/news.d: shipped config snippets, not edited conffiles | drop-ins under `/etc/.../conf.d/` or `.d/` dirs; never rewrite user conffiles |
| Arch pacman hooks: `Target`, `Operation`, `Depends`, `When` | hooks in `etc/pacman.d/hooks/` with correct triggers; exit 0 in chroot/unbooted root |
| Debian `dh_installdeb` maintainer scripts run on EVERY install/upgrade/remove | scriptlets must be idempotent and handle upgrade-from-any-version |

## Unit authoring rules

- **`Type=` correctness**: `simple`/`exec` for foreground daemons, `notify` only when the daemon actually sends `READY=1`, `oneshot`+`RemainAfterExit` for setup units, `dbus`/`notify` never guessed.
- **`ExecStart=` absolute path**, no shell wrappers unless required; arguments not inline in unit files where a config file exists.
- **`Restart=` policy explicit**: `on-failure` default for daemons; `no` for oneshot/boot-critical; document why.
- **Hardening where free**: `NoNewPrivileges=`, `ProtectSystem=`, `PrivateTmp=`, `ProtectHome=` — apply the ones that don't break function; don't cargo-cult all of them.
- **`ConditionPathExists=`/`ConditionVirtualization=`** for optional hardware/features instead of scriptlet `if` checks when possible.
- **Timers over cron**: `OnCalendar=` monotonic where possible; `Persistent=true` only when missed runs matter.
- **Sockets over polling**: `Accept=no` for single-service sockets; prefer socket activation for on-demand daemons.

## Scriptlet/hook rules

- **Idempotent**: safe to run twice, safe on upgrade, safe on reinstall.
- **Chroot/unbooted-root safe**: exit 0 (or skip gracefully) when `/run` isn't a tmpfs, systemd isn't PID 1, or the target root isn't the running system. Pacman hooks especially — an upgrade inside chroot must not fail the transaction.
- **Never fail the transaction** for best-effort steps; reserve nonzero exits for steps without which the package is broken.
- **No secrets, no network at install time** unless the package's purpose requires it (and then it's documented).
- **Conffiles**: ship defaults under `/usr/share/<pkg>/` or `/etc/<pkg>/` with `.pacnew` semantics via `backup=`; user edits survive upgrades.
- **State dirs**: `/var/lib/<pkg>` via tmpfiles.d or scriptlet with correct ownership; never hardcode another component's state path.

## Verification

```sh
systemd-analyze verify --root=<staged-root> <unit files>   # where systemd exists
bash -n <scriptlets/hooks>
# staged-root install test:
pacman -U --root /tmp/root --dbpath /tmp/root/var/lib/pacman <pkg>.pkg.tar.zst
find /tmp/root/etc/systemd/system -name "*.wants" -type l   # symlinks correct?
```

In a VM/QEMU where possible: boot once, `systemctl --failed` empty, `journalctl -b -p err` clean, `systemd-analyze security <unit>` reviewed.

## Anti-patterns

- `ExecStart=/bin/sh -c "..."` when a real binary or config exists
- Scriptlets that `systemctl restart` services unconditionally on upgrade (can kill running sessions; prefer `try-restart` semantics or let the unit's own logic handle it)
- Pacman hooks that fail in chroot or require network
- Editing user conffiles in place instead of shipping `.d/` drop-ins
- Polling loops in daemons where an event mechanism (inotify, dbus, socket activation) exists
- Units without `Documentation=`/`Description=` or with vague ones
