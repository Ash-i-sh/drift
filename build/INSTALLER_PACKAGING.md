# Drift installer packaging

The published ZIPs remain available for portable Windows use and as alternate Mac downloads. These steps create additional installation formats.

## The planner window in the Windows package

`Drift-Windows-x64.zip` holds the planner in `Drift/runtime/planner/`. Windows Setup and the Store package take it from there, so nothing has to be added for them. The Mac packages do not have it.

| In `runtime/planner/` | What it is |
| --- | --- |
| `DriftPlanner.exe` | The window, built from `planner/host` by `build/planner_host.py` |
| `Microsoft.Web.WebView2.Core.dll`, `WebView2Loader.dll` | The two files of Microsoft that connect it to WebView2 |
| `web/` | The page and its pictures, a copy of `planner/web` |
| `WebView2-LICENSE.txt`, `WebView2-NOTICE.txt` | The licence and notices for the two files |

`build/bundle.py` builds and copies all of it. It needs `toolchain/webview2/` with the two DLLs, `LICENSE.txt` and `NOTICE.txt` from the package `Microsoft.Web.WebView2` on nuget.org, and stops with a message when one of the DLLs is missing. The compiler is the one of .NET Framework 4, which is part of Windows. Check the result with `python build/planner_pack_test.py`.

The package does not contain the WebView2 runtime itself. Windows 11 has it, and so do most computers with Windows 10. When it is missing, Drift says so, offers the page of Microsoft and opens the tasks instead. Do not install it from Setup without asking the user.

`DriftPlanner.exe` is a second program in the package. Sign it together with `Drift.exe` when there is a certificate. It writes only into `%LOCALAPPDATA%\Drift\planner`, and that folder can be deleted while Drift is closed: what people write is in `planner.json` beside it.

## Windows Setup

The **Windows Setup** workflow takes a release tag. It downloads `Drift-Windows-x64.zip` and `SHA256SUMS.txt`, checks the version and SHA-256, and builds an unsigned per-user EXE with NSIS and the .NET Framework compiler. The Windows runner installs the exact EXE, compares every installed file with the ZIP, exercises reinstall, a simulated update, downgrade refusal and uninstall, and checks custom folders and Windows registration. Publish the EXE from the successful run’s **Drift-Windows-Setup** artifact. Add its SHA-256 to the release checksums without dropping the other assets.

For local builds on Windows, place the ZIP and checksums under `dist` and put NSIS 3 on PATH. Both commands accept `--makensis` with a path to `makensis.exe`.

    python build/test_windows_setup.py
    python build/windows_setup.py

The local test redirects the shortcut and registration to a temporary folder. Only the workflow tests the real Start menu and current-user registry. The production build writes `dist/Drift-Setup-x64.exe`. The default install folder is `%LOCALAPPDATA%\Programs\Drift`. Keep `Drift-Windows-x64.zip` on GitHub for portable installs and in-app updates. The updater runs from the incoming runtime, leaves the installer marker and uninstaller in place, and refreshes the registered version for the matching folder.

## Microsoft Store MSIX

First reserve the app in Microsoft Partner Center. Open **Product identity** and copy the package identity name, publisher, publisher display name, and your reserved app name. Run this from the repository root using the Python runtime and MakeAppx from the existing toolchain:

    toolchain/py/python.exe -B build/store_msix.py dist/Drift-Windows-x64.zip dist/Drift-Store-x64.msix --makeappx "PATH/TO/MakeAppx.exe" --identity-name "PARTNER_CENTER_NAME" --publisher "CN=PARTNER_CENTER_PUBLISHER" --publisher-display-name "PARTNER_CENTER_DISPLAY_PUBLISHER" --display-name "RESERVED_APP_NAME"

Use the exact values from Partner Center. Paste the publisher value as shown there, including any CN prefix that it already has. The ZIP version must agree with app/channel.json. The script uses the ZIP's Windows runtime and copies the matching source payload into the package. The MSIX disables Drift's portable self-updater and Registry startup toggle. Microsoft Store handles updates. Theme downloads still follow the preference in Appearance.

You can use --preview instead of the four identity arguments to check the package format with a separate test identity. The preview is unsigned and can't be submitted as the reserved app. Verify the unpacked runtime with build/test_store_msix.py. A successful unpack and runtime smoke test does not certify or install the package.

The manifest declares full trust for the desktop companion and the notification-listener capability for optional notification previews. Check the Partner Center capability review and certification workflow before submission. Microsoft signs the Store package after certification. [Microsoft Store readiness checklist](https://learn.microsoft.com/en-us/windows/apps/publish/store-readiness-checklist)

## macOS disk images

The GitHub Actions workflow downloads the release ZIPs, checks their SHA-256 values, and builds a read-only DMG for each architecture. Each volume contains Drift.app and a shortcut to Applications. The matching macOS runner mounts the image, validates its layout, verifies the Python architecture and loads Drift with a Qt application before uploading the DMG. Standard runners for public repositories are free. [GitHub Actions billing](https://docs.github.com/en/actions/concepts/billing-and-usage)

The DMGs package the existing Mac app. They are unsigned and have not been notarized. [Apple distribution packaging](https://developer.apple.com/documentation/xcode/packaging-mac-software-for-distribution)
