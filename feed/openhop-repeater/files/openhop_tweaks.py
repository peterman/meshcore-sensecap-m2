"""Small edits to openHop for the SenseCAP M2.

Run at build time: python3 openhop_tweaks.py <dir containing repeater/> <build id>.
Each edit must match exactly once, so an openHop update that changes the code
fails the build instead of silently dropping the edit.
"""
import re
import sys
from pathlib import Path

lib = Path(sys.argv[1])
build_id = sys.argv[2]
assets = lib / "repeater/web/html/assets"


def bundle(prefix, old):
    """The web app's file names change with every openHop release."""
    hits = [p for p in assets.glob(prefix + "-*.js") if old in p.read_text()]
    if len(hits) != 1:
        sys.exit(f"openhop_tweaks: {old[:60]!r} not found in exactly one {prefix}-*.js")
    return hits[0]


def edit(path, old, new):
    s = path.read_text()
    if s.count(old) != 1:
        sys.exit(f"openhop_tweaks: pattern not found exactly once in {path.name}: {old[:60]!r}")
    path.write_text(s.replace(old, new))


def edit_re(path, pattern, new):
    """Like edit(), for code whose minified variable names change between releases."""
    s = path.read_text()
    s, n = re.subn(pattern, new, s)
    if n != 1:
        sys.exit(f"openhop_tweaks: pattern not found exactly once in {path.name}: {pattern[:60]!r}")
    path.write_text(s)


# SQLite: the database lives in RAM (tmpfs) on the M2, so SQLite's own page cache only
# duplicates it, and openHop keeps one connection per thread (11 on a running M2), each
# with a cache of up to 2 MB. Cap it at 256 kB per connection. Also checkpoint the WAL
# every 256 pages instead of 1000 and cut it back to 1 MB afterwards, so it stays about
# 1 MB instead of growing to 4 MB.
edit(lib / "repeater/data_acquisition/sqlite_handler.py",
     '            conn.execute("PRAGMA busy_timeout=5000")\n            self._local.conn = conn\n',
     '            conn.execute("PRAGMA busy_timeout=5000")\n'
     '            conn.execute("PRAGMA cache_size=-256")\n'
     '            conn.execute("PRAGMA wal_autocheckpoint=256")\n'
     '            conn.execute("PRAGMA journal_size_limit=1048576")\n'
     '            self._local.conn = conn\n')

# Setup wizard: point M2 owners at the right connection card.
old = "{key:`gpio`,title:`HAT GPIO Based Device`,"
edit(bundle("Setup", old), old, "{key:`gpio`,title:`SenseCAP M2 / other GPIO device`,")

# Dashboard: don't show the "Plugin manager is unavailable" banner. That service
# isn't part of this image (plugins don't fit in the M2's memory).
old = "/unavailable|503/i.test(t)}finally"
edit_re(bundle("Dashboard", old), r"(\w+)\.value=/unavailable\|503/i\.test\(t\)\}finally",
        r"\1.value=!1}finally")

# Sidebar: show this image's build as a badge on its own line under the
# R:/Core: version badges (there's no room for a third one beside them).
# The badge row is the flex row declared right before the version details panel.
idx = bundle("index", "M19 9l-7 7-7-7`},null,-1)]],2))])")
edit_re(idx, r"(\w+)=\{class:`flex items-center gap-2`\}(?=,\w+=\{key:0,class:`mt-2 glass-card)",
        r"\1={class:`flex items-center gap-2`,style:{flexWrap:`wrap`}}")
badge = ("{style:{flexBasis:`100%`}},[\\1(`span`,{class:`glass-card px-2 py-1 text-xs "
         "font-medium rounded border text-content-secondary dark:text-content-muted border-stroke-subtle "
         "dark:border-stroke`,title:`meshcore-sensecap-m2 build`},`M2:" + build_id + "`)])")
edit_re(idx, r"(\w+)(\(`path`,\{[^{}]*d:`M19 9l-7 7-7-7`\},null,-1\)\]\],2\)\))\]\)",
        r"\1\2,\1(`div`," + badge + "])")

# Policy editor: offer the transport_scope field that patch 002 adds to the policy
# engine (name of the matching transport key / region, e.g. `de-sn-dd`). Only
# equals/not_equals: the engine's `in` on a string value is a substring test, so
# `de-sn` would also match `de-sn-dd`.
old = "{value:`channel_decryptable`,label:`Channel Decryptable`,valueTypes:[`boolean`],operators:[`equals`,`not_equals`]},"
edit(bundle("Configuration", old), old,
     old + "{value:`transport_scope`,label:`Transport Scope`,valueTypes:[`string`],operators:[`equals`,`not_equals`]},")
