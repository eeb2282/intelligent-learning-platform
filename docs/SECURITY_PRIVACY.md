# Security, privacy and data persistence

Status: **safe local release** (home Wi-Fi, synthetic data only until clearance). Nothing here is legal advice or a
compliance claim; see "Before hosting" for what is still required.

## 1. Data inventory

| Data | Where | Why | Retention | Who can access |
|---|---|---|---|---|
| Parent login (username, password hash) | `auth_user`, SQLite | sign-in | until the parent deletes the account | the parent (hash only; no plain passwords stored) |
| Household name | `accounts_household` | grouping | as above | the household's parent |
| Learner profile: nickname, avatar, age in years, school grade label, starting estimates, goals text, display settings | `accounts_learnerprofile` | personalisation | until the parent deletes the profile | that household's parent; the learner while in child mode |
| Activities and attempts (skill, mode, hints, response, correct, misconception) | `learning_activity`, `learning_attempt` | scoring, mastery, history (kept, never overwritten) | until profile deletion | parent dashboard/export |
| Review cards, placements, XP events | `learning_reviewcard`, `learning_placement`, `learning_xpevent` | spaced review, provisional placement, rewards | until profile deletion | parent |
| Writing: prompt, original text, revisions, rule feedback | `learning_writingsubmission`, `learning_writingrevision` | writing lessons and history | until profile deletion | parent |
| Chess games (moves, result, bot) | `learning_chessgame` | review | until profile deletion | parent |
| Sessions (signed-in state, child-mode learner id, last-seen time) | `django_session` | stay signed in | 8 h, browser-close, 15 min idle in the parent area | server only |
| Backups of the whole database | `data/backups/` | recovery | newest 14 kept; delete with `backup_db --purge-all` | the Mac's owner account |
| Failed-sign-in counters | process memory (Django cache) | lockout | 15 min, lost on restart | server only |

Not collected: date of birth, full name, school, address, photo, email, phone, location, device identifiers,
microphone/camera audio or video, analytics, advertising identifiers. No third-party scripts, fonts or CDNs
(CSP `default-src 'self'`).

Where files live: `data/ilp.sqlite3` (+ `-wal`/`-shm` while running), `data/backups/`, `data/.secret_key`.
The `data/` folder is created `0700`, the key `0600`, backups `0600` in a `0700` folder, and `data/`, `*.sqlite3*`,
`.env*` (except `.env.example`) and exports are git-ignored.

## 2. Guarantees

- **No microphone, camera or location**: `Permissions-Policy` denies them and a test fails if any script uses
  `getUserMedia`, `MediaRecorder` or speech recognition.
- **No external AI**: `EXTERNAL_AI_ENABLED=true` makes the app refuse to start. No child data leaves the Mac.
- **No child data in logs**: no code logs names, answers or writing (a test scans every logger call). The only
  security log line is "sign-in lockout started" with the scope and the client address. Note that the development
  server prints one access line per request (method, URL path, status); paths contain only random profile ids.
- **Isolation**: every record is reached through the signed-in parent's household; child mode keeps the learner id
  only in the server-side session and parent pages redirect to the password prompt while it is active.

**Read-to-Me caveat.** Read-to-Me uses the device's built-in speech synthesis. The page sends nothing to a server of
ours, but the operating system decides how a voice runs: some iOS/macOS "enhanced" or network voices may process text
online. The text read aloud is lesson content, not typed child writing, but this has **not** been verified per
device; use an offline/downloaded voice and keep Wi-Fi-only use until reviewed.

## 3. Authentication and sessions

- Parent sign-in, the unlock screen, export/delete confirmation and password change share a lockout: **5 wrong
  passwords per username + address in 15 minutes** locks that pair for the rest of the window, even for the correct
  password (`LOGIN_MAX_FAILURES`, `LOGIN_LOCK_SECONDS`). A looser per-address limit (20) stops username spraying.
  Errors are generic and never say whether a username exists.
- Passwords: Django validators (min 10 characters, not common, not numeric, not similar to the username) on every change at
  `/family/password/` (needs the current password).
- Idle timeout: the parent area signs out after 15 minutes without a request (`PARENT_IDLE_SECONDS`); child-mode
  activity keeps the session alive, and leaving child mode, export and delete always need the password (10 min re-auth window).
- CSRF is enforced on every POST (tests post without a token to every parent endpoint and scan all templates).
- Cookies are `HttpOnly`, `SameSite=Lax`; `Secure` plus HTTPS redirect and HSTS apply whenever `LOCAL_NETWORK` is not set.

## 4. Data persistence

- SQLite runs in **WAL** mode with a 20 s busy timeout, `synchronous=NORMAL`, foreign keys on and `IMMEDIATE`
  write transactions, so simultaneous taps queue instead of failing.
- Attempt recording is one transaction with an idempotency key, a row lock and a closed-activity check: a double tap,
  stale page or retry cannot score twice, and an interruption mid-write rolls everything back (tested).
- **Backups**: `run.sh`/`run_lan.sh` take one verified backup per day at start (`backup_db --daily`); `scripts/backup.sh`
  takes one on demand. Each is written with SQLite's online backup API, checked with `integrity_check` and
  `foreign_key_check`, and discarded if the check fails.
- **Restore**: stop the site; `python3 manage.py restore_db` (lists), then `restore_db <file> --yes`. The backup is verified
  first, the current database is backed up, the copy is verified and swapped in, and stale WAL files are removed.
- Copy backups to a second place (external drive) yourself; a single Mac disk is a single point of failure.

## 5. Export, deletion, retention

- Export (parent, password required): `/family/learner/<id>/export/` returns JSON with **every field of every record
  of that learner**, generated from the models so new tables are included automatically.
- Delete (password + typed nickname): removes the profile and, by cascade, all of its records (tested for every model).
- **Backups keep older copies** of a deleted profile until they rotate out (14 backups). To remove them now run
  `python3 manage.py backup_db --purge-all`, then take a fresh backup. Exported JSON files you saved are yours to delete.
- There is no automatic expiry of learning history (it is the product). Review the data yearly.

## 6. Threat model: home Wi-Fi

In scope and mitigated: a child opening a sibling's profile or the parent area (server-side isolation, password
re-entry); password guessing by a child or guest (lockout, 10-character minimum); a shared iPad left signed in (idle
timeout, child mode); disk loss or corruption (daily verified backups, WAL); other users of the Mac (owner-only files).

Not mitigated, accepted for home use: anyone on the same Wi-Fi can read traffic because it is **plain HTTP** (use a
strong WPA2/WPA3 password, never a guest or public network; `run_lan.sh` refuses non-private addresses); anyone with
the Mac's unlocked account or disk (enable FileVault) can read `data/`; the lockout counters reset on restart and
assume one server process (`--workers 1`); a malicious parent-level user is trusted. Never port-forward the site.

## 7. `check --deploy`

With production settings and a real 50+ character `SECRET_KEY`, `manage.py check --deploy` reports only:
`W005` (HSTS include-subdomains) and `W021` (HSTS preload). Both are deliberate: they affect every subdomain of the
final domain and are hard to undo; decide them with the hosting domain. HSTS defaults to 3600 s until HTTPS is proven.
`W009` appears only for a short/placeholder key.

## 8. Before any hosting or real children's data

1. Legal review of COPPA (US), GDPR-K / Jordan data-protection requirements for the actual users' locations; parental
   consent and notice text; no compliance is claimed here.
2. HTTPS end to end (certificate, `SECURE_*` settings, HSTS, trusted proxy and real client addresses for lockout),
   shared cache (database or Redis) so lockouts work across workers.
3. Hosting-provider terms: data location, subprocessors, encryption at rest, backup retention and deletion, breach process.
4. Move off SQLite to PostgreSQL (or keep one worker), encrypted off-site backups, access logging for the operator.
5. Two-factor or at least a stronger parent credential policy; separate admin access; dependency pinning and updates.
6. Incident plan, data-subject request process, remove `SYNTHETIC_ONLY` only after the above.
