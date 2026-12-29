# Cursor Workspace Migration

An unofficial, experimental utility for a one-time migration of Cursor IDE workspaces from Windows to macOS, using a PowerShell exporter and a Python importer. No GitHub repository, cloud sync or network connection is needed for the migration itself.

> **Warning:** Cursor's internal storage is version-dependent. The migration method has been successfully used on a real Windows-to-macOS migration; broader compatibility testing is still pending. Keep your source machine and an independent backup intact. The importer replaces selected destination storage; it does not merge existing conversations.

## What is transferred

| Data | Support |
| --- | --- |
| Selected project folders, hidden files and local Git history | Copied |
| Global AI conversation databases | Copied; restoration is best effort |
| Single-folder workspace chat databases | Remapped in a separate phase |
| Plans, agent transcripts, rules, skills, commands and agents | Copied where present; visibility may depend on paths and Cursor version |
| Settings, shortcuts, snippets, profiles, tasks and local file history | Copied where present |
| Extensions and project runtimes | Reinstall on macOS |
| Global MCP configuration | Backed up on Windows; manually review and migrate |
| Authentication and OS credential stores | Sign in again |
| Multi-root workspaces, checkpoints and embedded path references | Not automatically remapped |

## Real-world migration validation

A successful one-time migration from a Windows Surface Laptop to a Mac was reported by the repository owner on December 29, 2026.

| Feature | Result |
| --- | --- |
| Project files and source code | ✅ Verified |
| AI chat history | ✅ Verified |
| Continuing previous AI conversations | ✅ Verified |
| Agent transcripts | ✅ Verified |
| Cursor settings and preferences | ✅ Verified |
| Keyboard shortcuts | ✅ Verified |
| Project and global rules | ✅ Verified |
| Local file history | ✅ Verified |
| AI-generated plan files | ❌ Failed — some migrated plan files are empty |

The migration succeeded for the eight features listed above, but AI-generated plan migration was unsuccessful: some migrated plan files were empty. The cause has not yet been established. No other issues or manual adjustments were reported. Exact operating system and Cursor versions were not recorded. This is a user-reported successful migration, not an automated integration test or a guarantee of compatibility with every Cursor version. The precise script revision used was not recorded.

## Requirements

- Windows with PowerShell and Robocopy.
- macOS with Cursor and Python 3 (standard library only).
- Prefer matching Cursor versions on both machines.
- Enough free disk space for the export and a full backup of existing Mac Cursor data.
- An external drive readable by both operating systems, or another trusted offline transfer method. exFAT is convenient but may not preserve symbolic links, ACLs or other filesystem metadata.

Download the two scripts from this repository. Review them before execution.

## Step 1 — Export on Windows

Save your work and completely exit Cursor. In PowerShell, navigate to the script directory and run:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\export-cursor.ps1
```

The execution policy change applies only to the current PowerShell process. Enter a new backup directory, for example `E:\CursorMigration`, followed by the full paths to each project. Press Enter on an empty line to finish.

Alternatively:

```powershell
.\export-cursor.ps1 -Destination 'E:\CursorMigration' -Projects @('C:\Users\you\Projects\app1','C:\Users\you\Projects\app2')
```

The export contains:

```text
CursorMigration/
  manifest.json
  User/
  CursorHome/
  Projects/
    1/
    2/
```

The manifest records original project paths. The exporter copies the Windows Cursor User directory and hidden .cursor directory, plus selected projects. It does not delete original data. A completed export has a manifest; do not use a partially copied export after an error.

## Step 2 — Prepare on macOS

Install Cursor, open it once, sign in, then quit with Cmd+Q. Connect the backup drive and locate its mount point:

```bash
ls /Volumes
python3 --version
python3 import-cursor.py prepare "/Volumes/USB/CursorMigration"
```

Replace USB with the drive's actual name. Enter MIGRATE only after reviewing the warning. The importer backs up existing Mac Cursor data to a timestamped directory in your home directory before restoring selected data.

Projects default to ~/Projects. Existing project directories are not overwritten; conflicting names receive numbered suffixes. For a custom destination:

```bash
python3 import-cursor.py prepare "/Volumes/USB/CursorMigration" --projects-dir ~/Documents/Projects
```

## Step 3 — Reconnect workspace history

Open every imported project folder in Cursor at least once, then completely quit Cursor again. Do not create new conversations yet, because the remap phase replaces the new workspace database.

```bash
python3 import-cursor.py remap "/Volumes/USB/CursorMigration"
```

Use the same --projects-dir argument if you customized it earlier.

Cursor stores workspace metadata in workspace.json. The importer matches the old Windows folder URI to the manifest and the new macOS folder URI to the copied project. When both matches are unique, it backs up the destination workspace directory and copies the old state.vscdb database and sidecars, preserving the new workspace.json. Ambiguous or missing matches are skipped and reported. The script does not rewrite SQLite values or internal conversation identifiers.

## Storage locations

| Purpose | Windows | macOS |
| --- | --- | --- |
| User data | %APPDATA%\Cursor\User | ~/Library/Application Support/Cursor/User |
| Workspace metadata | User/workspaceStorage | User/workspaceStorage |
| Global storage | User/globalStorage | User/globalStorage |
| Plans and agent files | %USERPROFILE%\.cursor | ~/.cursor |
| Settings | User/settings.json | User/settings.json |

These are observed conventions, not a guaranteed public storage API.

## Verify before deleting anything

- [ ] Project files and hidden files are present.
- [ ] Git history and uncommitted work are present.
- [ ] Previous chats are visible and can be opened.
- [ ] Plans and agent transcripts are accessible.
- [ ] Settings, snippets, rules and shortcuts are correct.
- [ ] Extensions and dependencies are installed for macOS.
- [ ] Projects build and tests pass.

## Troubleshooting and recovery

If chat history is missing, confirm that you opened the exact imported folder (including any numbered suffix), that Cursor is fully closed, and that the remap output reports exactly one Windows and one Mac match. Inspect workspace.json in both workspaceStorage directories. Multi-root .code-workspace files and path-based agent transcript associations may need manual repair.

Windows terminal settings, absolute executable paths, virtual environments, keyboard shortcuts and MCP commands may need adjustment. Reinstall platform-specific extensions and dependencies. Review MCP configuration privately before restoring it; it may contain secrets.

To roll back, quit Cursor and retain a copy of the current Mac directories, then restore the User and CursorHome directories from the timestamped pre-migration snapshot to their original Mac locations. If either directory did not exist before migration, remove its newly imported counterpart only after backing it up. The snapshot path is printed by prepare and recorded in the .cursor-migration.json file in the projects directory. Imported projects are separate and can be retained. Do not rerun prepare over a partial migration without reviewing the snapshot and copied files.

## Privacy

Exports may contain proprietary source code, uncommitted files, API keys, conversation history, credentials, MCP configuration and personal filesystem paths. Keep them on trusted, preferably encrypted storage. Never commit an export or a migration snapshot to this repository. The scripts themselves make no network requests. The .gitignore is a convenience, not a guarantee against accidental disclosure.

## Known limitations and roadmap

- **Known issue: AI-generated plans.** In the reported migration, some plan files were empty after migration. Preserve the original Windows plan files and backup, and compare file sizes and contents before and after transfer. Copying the plan directory alone does not establish that plans have been restored successfully. Root cause and a fix are pending.

- One successful real-world migration has been reported; broader cross-version and automated integration testing remain pending.
- No automated integrity verification or dry-run mode yet.
- No automatic extension installation or MCP configuration import.
- No automatic rewriting of paths inside settings, conversations, transcripts, checkpoints or multi-root workspaces.
- Filesystem links and platform-specific metadata may not survive transfer.
- A failed import may require manual recovery from the Mac snapshot.

Contributions and sanitized bug reports are welcome. Include Cursor versions, operating systems and relevant error messages, but never upload actual conversation databases or backups.

## License

See [LICENSE](LICENSE). This project is independent of and not affiliated with Cursor.
