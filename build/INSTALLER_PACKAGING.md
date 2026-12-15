# Drift installer packaging

The published ZIPs remain available for portable Windows use and as alternate Mac downloads. These steps create additional installation formats.

## Microsoft Store MSIX

First reserve the app in Microsoft Partner Center. Open **Product identity** and copy the package identity name, publisher, publisher display name, and your reserved app name. Run this from the repository root using the Python runtime and MakeAppx from the existing toolchain:

    toolchain/py/python.exe -B build/store_msix.py dist/Drift-Windows-x64.zip dist/Drift-Store-x64.msix --makeappx "PATH/TO/MakeAppx.exe" --identity-name "PARTNER_CENTER_NAME" --publisher "CN=PARTNER_CENTER_PUBLISHER" --publisher-display-name "PARTNER_CENTER_DISPLAY_PUBLISHER" --display-name "RESERVED_APP_NAME"

Use the exact values from Partner Center. Paste the publisher value as shown there, including any CN prefix that it already has. The ZIP version must agree with app/channel.json. The script uses the ZIP's Windows runtime and copies the matching source payload into the package. The MSIX disables Drift's portable self-updater and Registry startup toggle. Microsoft Store handles updates. Theme downloads still follow the preference in Appearance.

You can use --preview instead of the four identity arguments to check the package format with a separate test identity. The preview is unsigned and can't be submitted as the reserved app. Verify the unpacked runtime with build/test_store_msix.py. A successful unpack and runtime smoke test does not certify or install the package.

The manifest declares full trust for the desktop companion and the notification-listener capability for optional notification previews. Check the Partner Center capability review and certification workflow before submission. Microsoft signs the Store package after certification. [Microsoft Store readiness checklist](https://learn.microsoft.com/en-us/windows/apps/publish/store-readiness-checklist)

## macOS disk images

The GitHub Actions workflow downloads the release ZIPs, checks their SHA-256 values, and builds a read-only DMG for each architecture. Each volume contains Drift.app and a shortcut to Applications. The matching macOS runner mounts the image, validates its layout, verifies the Python architecture and loads Drift with an offscreen Qt application before uploading the DMG. Standard runners for public repositories are free. [GitHub Actions billing](https://docs.github.com/en/actions/concepts/billing-and-usage)

The DMGs package the existing Mac app. They are unsigned and have not been notarized. [Apple distribution packaging](https://developer.apple.com/documentation/xcode/packaging-mac-software-for-distribution)
