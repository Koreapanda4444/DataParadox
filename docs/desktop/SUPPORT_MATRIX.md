# Desktop support and validation scope

| Environment | Distribution / scope | Evidence |
|---|---|---|
| Windows x64 | Native installer and complete portable folder | Windows package workflow; installed EXE acceptance, CLI, uninstall and clean-runner upgrade/reinstall jobs. Actual OS caption/version in `windows-os.json`. Final pass/fail recorded in acceptance audit. |
| Windows 10 / 11 x64 editions | Intended deployment targets; no manual physical edition-specific certification claimed | Requires end-user OS validation; Windows Server runner checks do not certify every desktop edition, display driver or security product. |
| Linux x64 | Source/offscreen GUI integration validated; no general desktop distribution support claim | Python 3.12/3.13 CI and local synthetic acceptance. Experimental frozen package tests are recorded separately. |
| macOS / ARM / 32-bit | Not validated; not a supported packaged release | No build/install/execution evidence. |

The clean Windows job installs no Python dependencies and removes host Python paths before executing bundled EXEs. GUI dependency paths must resolve inside the frozen bundle. It remains a hosted runner, rather than a physical Windows 10/11 user-machine survey.

Installers are unsigned. Automatic updates and platform signing/notarization are outside this release. Preserve `.dpx` with `.dpx.data` and the referenced original bytes. Installation/removal never makes private files safe for sharing.

Verified release source: `717dc94f7beb14b16fc2e0833e5210d065ee82d5`. Native build, separate-runner upgrade and reinstall passed on Microsoft Windows Server 2025 Datacenter 10.0.26100 x64: https://github.com/Koreapanda4444/DataParadox/actions/runs/51624966507 . See [FINAL_REPORT.md](FINAL_REPORT.md) and [release.json](validation/release.json).
