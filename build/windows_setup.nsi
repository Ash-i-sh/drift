Unicode true
RequestExecutionLevel user
!include "MUI2.nsh"
!include "x64.nsh"
!define KEY "Software\Microsoft\Windows\CurrentVersion\Uninstall\Drift"
!define RUNKEY "Software\Microsoft\Windows\CurrentVersion\Run"
!ifdef TESTROOT
  !define BASE "${TESTROOT}\Local App Data"
  !define LINK "${TESTROOT}\Drift.lnk"
  !define INI "${TESTROOT}\test.ini"
!else
  !define BASE "$LOCALAPPDATA"
  !define LINK "$SMPROGRAMS\Drift.lnk"
!endif

Name "Drift"
OutFile "${OUTPUT}"
InstallDir "${BASE}\Programs\Drift"
BrandingText "Drift  ${VERSION}"
VIProductVersion "${VERSION}.0"
VIAddVersionKey "ProductName" "Drift"
VIAddVersionKey "FileDescription" "Drift Setup"
VIAddVersionKey "FileVersion" "${VERSION}"
VIAddVersionKey "ProductVersion" "${VERSION}"
VIAddVersionKey "LegalCopyright" "Drift contributors"
ManifestDPIAware true
SetCompress off
CRCCheck force
!define MUI_ICON "..\app\Drift.ico"
!define MUI_UNICON "..\app\Drift.ico"
!define MUI_DIRECTORYPAGE_TEXT_TOP "Install Drift for your Windows account. Setup adds a Start menu shortcut. Quit any running copy from the system tray before continuing."
!define MUI_DIRECTORYPAGE_VARIABLE $INSTDIR
!define MUI_PAGE_CUSTOMFUNCTION_PRE choose
!insertmacro MUI_PAGE_DIRECTORY
!insertmacro MUI_PAGE_INSTFILES
!define MUI_FINISHPAGE_RUN "$INSTDIR\Drift.exe"
!insertmacro MUI_PAGE_FINISH
!define MUI_UNCONFIRMPAGE_TEXT_TOP "Remove Drift from this account? Your settings and downloaded characters will stay on this computer."
!insertmacro MUI_UNPAGE_CONFIRM
!insertmacro MUI_UNPAGE_INSTFILES
!insertmacro MUI_LANGUAGE "English"

Var previous
!macro previous
  !ifdef TESTROOT
    ReadINIStr $previous "${INI}" "Uninstall" "InstallLocation"
  !else
    ReadRegStr $previous HKCU "${KEY}" "InstallLocation"
  !endif
!macroend

Function .onInit
  ${IfNot} ${RunningX64}
    MessageBox MB_ICONSTOP "Drift needs 64-bit Windows." /SD IDOK
    Abort
  ${EndIf}
  SetRegView 64
  SetShellVarContext current
  !insertmacro previous
  StrCmp $previous "" done
  IfFileExists "$previous\Drift.install" 0 missing
  StrCpy $INSTDIR "$previous"
  Goto done
  missing:
  StrCpy $previous ""
  done:
FunctionEnd

Function choose
  StrCmp $previous "" +2
  Abort
FunctionEnd

Function un.onInit
  SetRegView 64
  SetShellVarContext current
  !insertmacro previous
  GetFullPathName $previous "$previous"
  GetFullPathName $INSTDIR "$INSTDIR"
  StrCmp $previous $INSTDIR +3
  MessageBox MB_ICONSTOP "Please uninstall the registered copy of Drift from Windows Settings." /SD IDOK
  Abort
FunctionEnd

!macro save field value
  !ifdef TESTROOT
    WriteINIStr "${INI}" "Uninstall" "${field}" '${value}'
  !else
    WriteRegStr HKCU "${KEY}" "${field}" '${value}'
  !endif
!macroend

!macro runHelper args
  File "/oname=InstallerFiles.exe" "${ENGINE}"
  nsExec::ExecToStack '"$PLUGINSDIR\InstallerFiles.exe" ${args}'
  Pop $0
  Pop $1
  StrCmp $0 "0" +4
  MessageBox MB_ICONSTOP "Drift could not finish. $1" /SD IDOK
  SetErrorLevel 1
  Abort
!macroend

Section "Drift"
  InitPluginsDir
  SetOutPath "$PLUGINSDIR"
  DetailPrint "Preparing Drift ${VERSION}"
  File "/oname=Drift.zip" "${PACKAGE}"
  WriteUninstaller "$PLUGINSDIR\Uninstall.exe"
  DetailPrint "Verifying and installing Drift"
  !insertmacro runHelper 'install "$INSTDIR" "$PLUGINSDIR\Drift.zip" "${SHA}" "$PLUGINSDIR\Uninstall.exe"'
  GetFullPathName $INSTDIR "$INSTDIR"
  SetOutPath "$INSTDIR"
  ClearErrors
  !insertmacro save "DisplayName" "Drift"
  !insertmacro save "DisplayVersion" "${VERSION}"
  !insertmacro save "Publisher" "Vijay Janarthanan"
  !insertmacro save "InstallLocation" "$INSTDIR"
  !insertmacro save "DisplayIcon" "$INSTDIR\Drift.exe"
  !insertmacro save "UninstallString" '"$INSTDIR\Uninstall.exe"'
  !insertmacro save "QuietUninstallString" '"$INSTDIR\Uninstall.exe" /S'
  !insertmacro save "URLInfoAbout" "https://drift.shutterisland.in/"
  !ifndef TESTROOT
    WriteRegDWORD HKCU "${KEY}" "NoModify" 1
    WriteRegDWORD HKCU "${KEY}" "NoRepair" 1
  !endif
  CreateShortCut "${LINK}" "$INSTDIR\Drift.exe"
  IfErrors 0 +4
  MessageBox MB_ICONSTOP "Drift is installed but Windows could not register it. Run Setup again to repair the shortcuts." /SD IDOK
  SetErrorLevel 2
  Abort
SectionEnd

Section "Uninstall"
  InitPluginsDir
  SetOutPath "$PLUGINSDIR"
  !insertmacro runHelper 'remove "$INSTDIR"'
  Delete "${LINK}"
  !ifdef TESTROOT
    DeleteINISec "${INI}" "Uninstall"
  !else
    ReadRegStr $0 HKCU "${RUNKEY}" "Drift"
    StrCmp $0 '"$INSTDIR\Drift.exe"' 0 +2
    DeleteRegValue HKCU "${RUNKEY}" "Drift"
    DeleteRegKey HKCU "${KEY}"
  !endif
  RMDir "$INSTDIR"
SectionEnd
