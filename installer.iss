; ===========================================
; DayPlan 2.7.0 安装脚本 (Inno Setup)
; ===========================================

#define MyAppName "DayPlan"
#define MyAppVersion "3.3.1"
#define MyAppPublisher "DayPlan"
#define MyAppURL "https://dayplan.app"
#define MyAppExeName "DayPlan.exe"

[Setup]
; 唯一应用标识（卸载注册表用）
AppId={{A1B2C3D4-E5F6-7890-ABCD-EF1234567890}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppPublisher={#MyAppPublisher}
AppPublisherURL={#MyAppURL}
AppSupportURL={#MyAppURL}/support
AppUpdatesURL={#MyAppURL}/updates
; 默认安装路径
DefaultDirName={autopf}\{#MyAppName}
; 启动菜单组
DefaultGroupName={#MyAppName}
; 许可协议
LicenseFile=license.txt
; 安装前显示欢迎信息
InfoBeforeFile=info_before.txt
; 输出路径
OutputDir=installer_output
OutputBaseFilename=DayPlan-{#MyAppVersion}-Setup
; 应用图标
SetupIconFile=app\resources\icon.ico
; 安装包图标
UninstallDisplayIcon={app}\{#MyAppExeName}
; 压缩
Compression=lzma2/ultra64
SolidCompression=yes
; 美化
WizardStyle=modern
; 权限（管理员 - 让开始菜单/桌面快捷方式能写）
PrivilegesRequired=admin
PrivilegesRequiredOverridesAllowed=dialog
; 最小 Windows 版本
MinVersion=10.0
; 支持架构
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
; 不显示"包括语言"提示
ShowLanguageDialog=yes
; 允许取消安装
AllowNoIcons=yes

[Languages]
Name: "chinesesimp"; MessagesFile: "installer_files\ChineseSimplified.isl"

[Tasks]
Name: "desktopicon"; Description: "Create a desktop shortcut"; GroupDescription: "Additional icons:"; Flags: checkedonce
Name: "launchafter"; Description: "Launch DayPlan after installation"; GroupDescription: "Additional icons:"; Flags: checkedonce

[Files]
; 主程序文件夹 - 复制整个 onedir 输出（包含 exe + _internal 子目录）
Source: "dist\DayPlan\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs
; 高清应用图标（多尺寸 ICO，桌面快捷方式直接引用）
Source: "app\resources\icon.ico"; DestDir: "{app}"; Flags: ignoreversion
; 注意：使用 ignoreversion 是开发友好的做法，发布正式版时建议去掉

[Icons]
; 开始菜单快捷方式（用单独的 icon.ico 显式指定，高清显示）
Name: "{group}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; IconFilename: "{app}\icon.ico"; IconIndex: 0
Name: "{group}\{cm:UninstallProgram,{#MyAppName}}"; Filename: "{uninstallexe}"
; 桌面快捷方式（默认创建，高清图标）
Name: "{autodesktop}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; IconFilename: "{app}\icon.ico"; IconIndex: 0

[Tasks]
Name: "launchafter"; Description: "Launch DayPlan after installation"; GroupDescription: "Additional icons:"; Flags: checkedonce

[Run]
Filename: "{app}\{#MyAppExeName}"; Description: "Launch {#MyAppName}"; Flags: nowait postinstall skipifsilent; Tasks: launchafter

[UninstallDelete]
; 卸载时可选删除用户数据（默认保留，给用户选择机会）
; Type: filesandordirs; Name: "{app}\*"

[Code]
// 安装前检查：是否已安装
function InitializeSetup(): Boolean;
var
  ResultCode: Integer;
begin
  // 检查是否已运行
  if CheckForMutexes('{#MyAppName}_Mutex') then
  begin
    MsgBox('DayPlan 正在运行，请先关闭后再安装。', mbError, MB_OK);
    Result := False;
  end
  else
    Result := True;
end;

// 安装后事件
procedure CurStepChanged(CurStep: TSetupStep);
begin
  if CurStep = ssPostInstall then
  begin
    // 这里可以加注册表项、首次运行配置等
  end;
end;
