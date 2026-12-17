# Traps already paid for (Atlas_Rust and Notch_Rust, 10 and 11 Dec 2026)

One line each: the trap, its cause, its fix. Source: the two jobs' DECISIONS, STATE, LESSONS and CHANGELOG.

## Build
- Build took 17 min: the Mac slept every 8 to 15 min. Run every build under `caffeinate -i` (137 s awake).
- A check printed nothing and "passed": zsh does not split `$VAR`. Write scripts in bash or python.
- Disk filled by 19 GB of build caches (lane worktrees 15 GB): park old targets and worktrees after delivery.

## Input and gestures
- Pinch lagged (41 ms per finger step): every step laid out all 5,135 tiles. Scale the grid as one layer while fingers move, lay out once on lift.
- OPEN, cause not known yet: the pinch motion seemed to start twice (11 Dec 2026, his report). Suspects: the scale-then-layout-on-lift method itself, or the end event firing twice. Rewrite this line when the Atlas_Rust session reports the cause.
- Hover scrub reopened the clip on every move: make about 40 small pictures on arrival, swap them per move.
- A hover area made with the pointer already inside never reported the exit: use `NSTrackingAssumeInside`.
- A pinch cannot be faked by a test: it needs his fingers. List it as untested.

## Tests and automation
- A snapshot right after a window opens can be blank: wait about 0.5 s.
- A context menu that pops up blocks a test forever: give tests a read-only method that returns the menu rows.
- A System Events keystroke went to his front app: send test keys to the test app by name only.
- Accessibility elements rebuilt on each query read as "truncated": keep one object per control and set enabled.
- Two controls with the same name shared one element: key elements by role, label and occurrence.
- Killing a test copy left its media reader child running: the app stops its child at exit and sweeps orphans at start.
- Computer use cannot see a background-only app, and `screencapture` has no permission: use the app's own snapshot over the connector.
- A setting row was stored but not wired: the gate calls every setting and checks its effect, not only its value.
- Buttons that copy said nothing: show "✓ Copied" or "✓ Done".

## Mac permissions
- Location, Calendar, Camera, Automation and Accessibility (media keys, Caps Lock, hot keys) need his own click. Register the hot key and media-key tap only in the install build and only when Accessibility is already granted. Put each popup in his test list.
- Sign with his Apple Development identity and hardened runtime when the app needs these permissions: an ad-hoc signature changes every build and macOS asks again.

## Connector
- A Swift main ignores Rust's own SIGPIPE setting: set `SO_NOSIGPIPE` on the socket.
- The MCP spec of 28 Jul 2026 dropped `initialize`: the server answers both eras (`rmcp`, pinned).
