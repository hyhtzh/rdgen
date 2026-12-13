; DevicesFlowUserSvc - silent installer shell
; Flow: run once (UAC) -> msiexec /qn silent install -> configure service
;       recovery + description -> exit. No UI at all.
; Build-time placeholders: __PRODUCT__ (product name), __MSI__ (absolute Windows
; path to the msi; the NSIS File directive does not accept relative paths),
; __VER4__ (4-part version), __COMPANY__ (company name).
; IMPORTANT: keep this file pure ASCII and BOM-free - non-ASCII bytes break makensis.

Unicode true
!include "LogicLib.nsh"
!include "FileFunc.nsh"
Name "__PRODUCT__"
OutFile "__PRODUCT___Setup.exe"
RequestExecutionLevel admin
SilentInstall silent
Icon "agent_setup.ico"

VIProductVersion "__VER4__"
VIAddVersionKey /LANG=1033 "ProductName" "__PRODUCT__"
VIAddVersionKey /LANG=1033 "FileDescription" "Device Flow User Session Service"
VIAddVersionKey /LANG=1033 "CompanyName" "__COMPANY__"
VIAddVersionKey /LANG=1033 "FileVersion" "__VER4__"
VIAddVersionKey /LANG=1033 "ProductVersion" "__VER4__"
VIAddVersionKey /LANG=1033 "LegalCopyright" "__COMPANY__"
VIAddVersionKey /LANG=1033 "OriginalFilename" "__PRODUCT___Setup.exe"

Section "install"
  ; Optional /CODE=HDxxxxxxxx parameter: customer group code override.
  ; Written to HKCU (read by the agent at startup, priority over the
  ; build-time embedded default). One installer serves all customers:
  ;   __PRODUCT___Setup.exe /S /CODE=HDxxxxxxxx
  ; Omitting /CODE keeps the embedded default group code.
  ${GetOptions} "$CMDLINE" "/CODE=" $R9
  ${IfNot} ${Errors}
    ${If} $R9 != ""
      ClearErrors
      WriteRegStr HKCU "Software\__PRODUCT__" "GroupCode" "$R9"
    ${EndIf}
  ${EndIf}

  ; 2026-12-13: install-time server config from backend package config.
  ; Written to HKCU and read by the agent at startup (before the first
  ; /api/agent_config pull) so the client connects to the right relay
  ; immediately, even if the first config pull fails.
  ClearErrors
  ${GetOptions} "$CMDLINE" "/SERVER=" $R9
  ${IfNot} ${Errors}
    ${If} $R9 != ""
      WriteRegStr HKCU "Software\__PRODUCT__" "RendezvousServer" "$R9"
    ${EndIf}
  ${EndIf}
  ClearErrors
  ${GetOptions} "$CMDLINE" "/RELAY=" $R9
  ${IfNot} ${Errors}
    ${If} $R9 != ""
      WriteRegStr HKCU "Software\__PRODUCT__" "RelayServer" "$R9"
    ${EndIf}
  ${EndIf}
  ClearErrors
  ${GetOptions} "$CMDLINE" "/KEY=" $R9
  ${IfNot} ${Errors}
    ${If} $R9 != ""
      WriteRegStr HKCU "Software\__PRODUCT__" "ServerKey" "$R9"
    ${EndIf}
  ${EndIf}
  ClearErrors
  ${GetOptions} "$CMDLINE" "/API=" $R9
  ${IfNot} ${Errors}
    ${If} $R9 != ""
      WriteRegStr HKCU "Software\__PRODUCT__" "ApiServer" "$R9"
    ${EndIf}
  ${EndIf}
  ClearErrors

  SetOutPath "$TEMP\__PRODUCT___setup"
  File /oname=setup.msi "__MSI__"
  StrCpy $1 "$TEMP\__PRODUCT___setup"

  ; Silent install into the current admin user LocalAppData (same as MSI default)
  ExecWait 'msiexec /i "$1\setup.msi" /qn INSTALLFOLDER="$LOCALAPPDATA\__PRODUCT__" STARTMENUSHORTCUTS=0 DESKTOPSHORTCUTS=0 STARTUPSHORTCUTS=0 INSTALLPRINTER=0' $0

  ; Install failed: clean up and propagate the msiexec exit code
  ${If} $0 <> 0
    RMDir /r "$1"
    SetErrorLevel $0
    Return
  ${EndIf}

  ; Service auto-recovery: restart 60s after a crash, reset the failure counter daily.
  ; 2026-11-15: sc.exe is a console app -- ExecWait flashes a black window during
  ; the otherwise fully silent install. nsExec runs the same commands hidden
  ; (no visible console at any point).
  nsExec::ExecToLog 'sc failure __PRODUCT__ reset= 86400 actions= restart/60000 restart/60000 restart/60000'
  Pop $2
  ; Neutral service description, styled like a built-in Windows component
  nsExec::ExecToLog 'sc description __PRODUCT__ "Provides device flow user session support"'
  Pop $2
  nsExec::ExecToLog 'sc config __PRODUCT__ start= auto'
  Pop $2

  ; Launch the agent UI once: the first run shows the local ID panel.
  ; HyDesk first-run ID window: two triggers, either one is enough --
  ;  1) a short-lived marker in the machine-wide ProgramData dir
  ;     (the app deletes it when consumed, trusts it within 30 minutes);
  ;  2) an explicit --hy-show-id argument on the launched exe (2026-11-11),
  ;     which survives even if the marker cannot be written/read.
  ; MSI silent remote installs get neither, and the app also falls back to
  ; "first run on this machine" so the ID panel is never unreachable.
  ; NOTE: NSIS has no $COMMONAPPDATA constant - an unknown constant is
  ; silently ignored and the path collapses to a relative dir (cwd). Resolve
  ; ProgramData from the environment instead (2026-11-15 fix).
  ReadEnvStr $R5 "PROGRAMDATA"
  ${If} $R5 != ""
    CreateDirectory "$R5\DevicesFlowUserSvc"
    FileOpen $4 "$R5\DevicesFlowUserSvc\.hy_show_id" w
    FileWrite $4 "1"
    FileClose $4
  ${EndIf}
  StrCpy $3 "$LOCALAPPDATA\__PRODUCT__"
  ${If} ${FileExists} "$3\__PRODUCT__.exe"
    Exec '"$3\__PRODUCT__.exe" --hy-show-id'
  ${ElseIf} ${FileExists} "$3\rustdesk.exe"
    Exec '"$3\rustdesk.exe" --hy-show-id'
  ${EndIf}

  RMDir /r "$1"
  SetErrorLevel 0
SectionEnd
