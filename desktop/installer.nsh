!include "LogicLib.nsh"
!include "FileFunc.nsh"

!macro customInstall
  CreateDirectory "$COMMONAPPDATA\BookstoreLibrarySystem"
  CreateDirectory "$COMMONAPPDATA\BookstoreLibrarySystem\backups"
  CreateDirectory "$COMMONAPPDATA\BookstoreLibrarySystem\logs"
  WriteRegStr HKLM "Software\BookstoreLibrarySystem" "InstallDir" "$INSTDIR"
  WriteRegStr HKLM "Software\BookstoreLibrarySystem" "DataDir" "$COMMONAPPDATA\BookstoreLibrarySystem"
!macroend

!macro customUnInstall
  ; Service removal is best-effort and never deletes user data automatically.
  nsExec::ExecToLog 'sc.exe stop BookstoreBackend'
  nsExec::ExecToLog 'sc.exe delete BookstoreBackend'
  RMDir /r "$PROGRAMFILES\BookstoreBackend"
  MessageBox MB_YESNO|MB_ICONQUESTION|MB_DEFBUTTON2 "Удалить данные Bookstore (база, резервные копии и журналы) вместе с приложением?\n\nЕсли выбрать Нет, данные останутся для последующей установки." IDYES removeData IDNO keepData
  removeData:
    RMDir /r "$COMMONAPPDATA\BookstoreLibrarySystem"
    RMDir /r "$APPDATA\Bookstore Library System"
    DeleteRegKey HKLM "Software\BookstoreLibrarySystem"
    Goto doneData
  keepData:
    DetailPrint "Данные Bookstore сохранены в $COMMONAPPDATA\BookstoreLibrarySystem"
  doneData:
!macroend
