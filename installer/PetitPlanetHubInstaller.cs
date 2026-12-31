using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.Drawing;
using System.Globalization;
using System.IO;
using System.IO.Compression;
using System.Net;
using System.Reflection;
using System.Runtime.InteropServices;
using System.Text;
using System.Threading;
using System.Windows.Forms;

[assembly: AssemblyTitle("Petit Planet Hub Installer")]
[assembly: AssemblyDescription("Bilingual PT-BR / EN Installer for Petit Planet Hub v1.0.0")]
[assembly: AssemblyProduct("Petit Planet Hub")]
[assembly: AssemblyVersion("1.0.0.0")]
[assembly: AssemblyFileVersion("1.0.0.0")]

namespace PetitPlanetHubInstaller
{
    static class Program
    {
        public const string RepoZipUrl = "https://github.com/redetho/petit-planet-hub/archive/refs/heads/main.zip";
        public const string ManifestUrl = "https://raw.githubusercontent.com/redetho/petit-planet-hub/main/manifest.json";
        public const string PythonInstallerUrl = "https://www.python.org/ftp/python/3.13.2/python-3.13.2-amd64.exe";
        public const string AppTitle = "Petit Planet Hub v1.0.0";
        public const string DefaultDataVersion = "2026.12.31.1";

        public static bool IsPt = CultureInfo.CurrentUICulture.TwoLetterISOLanguageName.Equals("pt", StringComparison.OrdinalIgnoreCase);

        public static string T(string pt, string en)
        {
            return IsPt ? pt : en;
        }

        [DllImport("kernel32.dll", SetLastError = true)]
        private static extern bool AttachConsole(int dwProcessId);

        [STAThread]
        static int Main(string[] args)
        {
            ServicePointManager.SecurityProtocol = SecurityProtocolType.Tls12 | (SecurityProtocolType)3072;

            bool uninstallMode = false;
            string testInstallDir = null;

            for (int i = 0; i < args.Length; i++)
            {
                string a = args[i];
                if (string.Equals(a, "--uninstall", StringComparison.OrdinalIgnoreCase))
                {
                    uninstallMode = true;
                }
                else if (string.Equals(a, "--test-install", StringComparison.OrdinalIgnoreCase) && i + 1 < args.Length)
                {
                    testInstallDir = args[i + 1];
                    i++;
                }
                else if (string.Equals(a, "--lang", StringComparison.OrdinalIgnoreCase) && i + 1 < args.Length)
                {
                    string langArg = args[i + 1].Trim().ToLowerInvariant();
                    IsPt = langArg.StartsWith("pt");
                    i++;
                }
            }

            if (!string.IsNullOrEmpty(testInstallDir))
            {
                AttachConsole(-1);
                InstallerEngine engine = new InstallerEngine(testInstallDir, false, false, true);
                engine.OnProgress += delegate(int pct, string msg)
                {
                    Console.WriteLine(string.Format("[{0,3}%] {1}", pct, msg));
                };
                try
                {
                    engine.RunInstall();
                    Console.WriteLine("TEST_INSTALL_OK");
                    return 0;
                }
                catch (Exception ex)
                {
                    Console.Error.WriteLine("TEST_INSTALL_FAIL: " + ex.Message);
                    engine.Log("ERROR: " + ex.ToString());
                    return 1;
                }
            }

            Application.EnableVisualStyles();
            Application.SetCompatibleTextRenderingDefault(false);
            Application.Run(new InstallerForm(uninstallMode));
            return 0;
        }
    }

    sealed class InstallerEngine
    {
        public delegate void ProgressHandler(int percent, string message);
        public event ProgressHandler OnProgress;

        public readonly string InstallDir;
        public readonly bool CreateShortcuts;
        public readonly bool EnableAutoStart;
        public readonly bool HeadlessTest;
        private readonly object _logLock = new object();

        public InstallerEngine(string installDir, bool createShortcuts, bool enableAutoStart, bool headlessTest)
        {
            InstallDir = Path.GetFullPath(installDir);
            CreateShortcuts = createShortcuts;
            EnableAutoStart = enableAutoStart;
            HeadlessTest = headlessTest;
        }

        private void Report(int pct, string msg)
        {
            Log(string.Format("[{0}%] {1}", pct, msg));
            if (OnProgress != null)
            {
                OnProgress(pct, msg);
            }
        }

        public void Log(string line)
        {
            try
            {
                lock (_logLock)
                {
                    Directory.CreateDirectory(InstallDir);
                    string logPath = Path.Combine(InstallDir, "install.log");
                    File.AppendAllText(logPath, DateTime.Now.ToString("yyyy-MM-dd HH:mm:ss") + " " + line + Environment.NewLine, Encoding.UTF8);
                }
            }
            catch
            {
            }
        }

        public static string GetDefaultInstallDir()
        {
            return Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData), "PetitPlanetHub");
        }

        public static bool IsInstalled(string dir)
        {
            return File.Exists(Path.Combine(dir, "app.py")) && Directory.Exists(Path.Combine(dir, ".venv"));
        }

        public static string GetStartupVbsPath()
        {
            return Path.Combine(
                Environment.GetFolderPath(Environment.SpecialFolder.ApplicationData),
                @"Microsoft\Windows\Start Menu\Programs\Startup\PetitPlanetHub_Watcher.vbs");
        }

        public static string GetDesktopShortcutPath()
        {
            return Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.DesktopDirectory), "Petit Planet Hub.lnk");
        }

        public static string GetStartMenuDir()
        {
            return Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.Programs), "Petit Planet Hub");
        }

        public void RunInstall()
        {
            Directory.CreateDirectory(InstallDir);
            Log("=== Iniciando instalacao em " + InstallDir + " ===");

            if (!HeadlessTest)
            {
                StopProcessesFromDir(InstallDir);
            }

            // Step 1: Download & Extract repo zip while preserving user_state.json and img_cache
            Report(10, Program.T("Baixando Petit Planet Hub do GitHub...", "Downloading Petit Planet Hub from GitHub..."));
            string tempRoot = Path.Combine(Path.GetTempPath(), "pph_inst_" + Guid.NewGuid().ToString("N"));
            Directory.CreateDirectory(tempRoot);
            string zipPath = Path.Combine(tempRoot, "repo.zip");
            string extractDir = Path.Combine(tempRoot, "extracted");

            try
            {
                DownloadFile(Program.RepoZipUrl, zipPath);
                Report(24, Program.T("Extraindo arquivos do aplicativo...", "Extracting application files..."));
                ZipFile.ExtractToDirectory(zipPath, extractDir);

                string[] subDirs = Directory.GetDirectories(extractDir);
                string sourceDir = subDirs.Length == 1 ? subDirs[0] : extractDir;
                CopyTreePreservingUserData(sourceDir, InstallDir);
                Report(34, Program.T("Arquivos atualizados com seguranca.", "Files updated safely."));
            }
            finally
            {
                TryDeleteDir(tempRoot);
            }

            // Step 2: Locate or install Python 3.10+
            Report(40, Program.T("Verificando Python 3.10+...", "Checking Python 3.10+..."));
            string pythonExe = FindPythonExe();
            if (string.IsNullOrEmpty(pythonExe))
            {
                Report(46, Program.T("Python nao encontrado. Baixando instalador oficial...", "Python not found. Downloading official installer..."));
                string pyTemp = Path.Combine(Path.GetTempPath(), "python-3.13.2-amd64.exe");
                try
                {
                    DownloadFile(Program.PythonInstallerUrl, pyTemp);
                    Report(54, Program.T("Instalando Python 3.13 (pode levar 1 minuto)...", "Installing Python 3.13 (may take 1 minute)..."));
                    int rc = RunProcess(pyTemp, "/quiet InstallAllUsers=0 PrependPath=1 Include_pip=1 Include_test=0 Include_doc=0", Path.GetTempPath());
                    Log("Python installer exit code: " + rc);
                    pythonExe = FindPythonExe();
                }
                finally
                {
                    TryDeleteFile(pyTemp);
                }
            }

            if (string.IsNullOrEmpty(pythonExe))
            {
                throw new Exception(Program.T(
                    "Nao foi possivel localizar ou instalar o Python 3.10+. Instale manualmente em python.org e tente novamente.",
                    "Could not find or install Python 3.10+. Please install it from python.org and try again."));
            }
            Log("Python encontrado: " + pythonExe);

            // Step 3: Create isolated .venv and install lightweight requirements
            string venvDir = Path.Combine(InstallDir, ".venv");
            string venvPython = Path.Combine(venvDir, @"Scripts\python.exe");
            string venvPythonW = Path.Combine(venvDir, @"Scripts\pythonw.exe");

            if (!File.Exists(venvPython))
            {
                Report(64, Program.T("Criando ambiente isolado (.venv)...", "Creating isolated environment (.venv)..."));
                int rcVenv = RunProcess(pythonExe, "-m venv \"" + venvDir + "\"", InstallDir);
                if (rcVenv != 0 || !File.Exists(venvPython))
                {
                    throw new Exception(Program.T(
                        "Falha ao criar ambiente Python isolado (.venv). Veja install.log.",
                        "Failed to create isolated Python environment (.venv). Check install.log."));
                }
            }

            Report(74, Program.T("Instalando componentes leves (pywebview + pillow)...", "Installing lightweight packages (pywebview + pillow)..."));
            string reqPath = Path.Combine(InstallDir, "requirements.txt");
            int rcPip = RunProcess(venvPython, "-m pip install --disable-pip-version-check --no-warn-script-location -r \"" + reqPath + "\"", InstallDir);
            if (rcPip != 0)
            {
                throw new Exception(Program.T(
                    "Falha ao instalar dependencias (pip). Verifique sua conexao e veja install.log.",
                    "Failed to install dependencies (pip). Check your connection and install.log."));
            }

            // Step 4: Ensure data/user_state.json exists with remote_manifest_url (never overwrite existing progress)
            Report(86, Program.T("Configurando atualizacoes automaticas...", "Configuring automatic updates..."));
            EnsureUserState();

            // Step 5: Shortcuts & optional AutoStart
            if (!HeadlessTest)
            {
                Report(92, Program.T("Criando atalhos...", "Creating shortcuts..."));
                string selfExe = Application.ExecutablePath;
                string uninstCopy = Path.Combine(InstallDir, "Desinstalar_PetitPlanetHub.exe");
                try
                {
                    if (!string.Equals(Path.GetFullPath(selfExe), Path.GetFullPath(uninstCopy), StringComparison.OrdinalIgnoreCase))
                    {
                        File.Copy(selfExe, uninstCopy, true);
                    }
                }
                catch (Exception ex)
                {
                    Log("Aviso ao copiar desinstalador: " + ex.Message);
                }

                string launcher = File.Exists(venvPythonW) ? venvPythonW : venvPython;
                string iconPath = Path.Combine(InstallDir, @"web\app.ico");

                if (CreateShortcuts)
                {
                    CreateShortcut(GetDesktopShortcutPath(), launcher, "\"" + Path.Combine(InstallDir, "app.py") + "\"", InstallDir, iconPath, Program.T("Abrir Petit Planet Hub", "Open Petit Planet Hub"));
                    string smDir = GetStartMenuDir();
                    Directory.CreateDirectory(smDir);
                    CreateShortcut(Path.Combine(smDir, "Petit Planet Hub.lnk"), launcher, "\"" + Path.Combine(InstallDir, "app.py") + "\"", InstallDir, iconPath, Program.T("Abrir Petit Planet Hub", "Open Petit Planet Hub"));
                    if (File.Exists(uninstCopy))
                    {
                        CreateShortcut(Path.Combine(smDir, Program.T("Desinstalar Petit Planet Hub.lnk", "Uninstall Petit Planet Hub.lnk")), uninstCopy, "--uninstall", InstallDir, iconPath, Program.T("Desinstalar Petit Planet Hub", "Uninstall Petit Planet Hub"));
                    }
                }

                if (EnableAutoStart)
                {
                    Report(96, Program.T("Ativando inicio automatico junto com o jogo...", "Enabling auto-start with the game..."));
                    string vbsPath = GetStartupVbsPath();
                    string startupDir = Path.GetDirectoryName(vbsPath);
                    Directory.CreateDirectory(startupDir);
                    string watcherScript = Path.Combine(InstallDir, "game_watcher.pyw");
                    string vbsContent =
                        "Set shell = CreateObject(\"WScript.Shell\")\r\n" +
                        "shell.CurrentDirectory = \"" + InstallDir + "\"\r\n" +
                        "shell.Run \"\"\"" + launcher + "\"\" \"\"" + watcherScript + "\"\"\", 0, False\r\n";
                    File.WriteAllText(vbsPath, vbsContent, Encoding.Default);
                    StartWatcher(vbsPath, InstallDir);
                }
            }

            Report(100, Program.T("Tudo pronto! Petit Planet Hub instalado com sucesso.", "All set! Petit Planet Hub installed successfully."));
        }

        private void EnsureUserState()
        {
            string dataDir = Path.Combine(InstallDir, "data");
            Directory.CreateDirectory(dataDir);
            string statePath = Path.Combine(dataDir, "user_state.json");
            if (File.Exists(statePath))
            {
                Log("user_state.json existente preservado.");
                return;
            }
            string json =
                "{\n" +
                "  \"caught_ids\": [],\n" +
                "  \"caught_crop_ids\": [],\n" +
                "  \"caught_flower_ids\": [],\n" +
                "  \"season\": \"winter\",\n" +
                "  \"dough_current\": 0,\n" +
                "  \"dough_goal\": 100000,\n" +
                "  \"show_dough_goal\": false,\n" +
                "  \"wood_count\": 0,\n" +
                "  \"always_on_top\": true,\n" +
                "  \"auto_neighbor_watch\": true,\n" +
                "  \"auto_hide_on_alt_tab\": true,\n" +
                "  \"sound_enabled\": true,\n" +
                "  \"seasonal_fx\": true,\n" +
                "  \"theme\": \"light\",\n" +
                "  \"language\": \"auto\",\n" +
                "  \"onboarding_done\": false,\n" +
                "  \"remote_manifest_url\": \"" + Program.ManifestUrl + "\",\n" +
                "  \"auto_check_updates\": true,\n" +
                "  \"data_version\": \"" + Program.DefaultDataVersion + "\"\n" +
                "}\n";
            File.WriteAllText(statePath, json, new UTF8Encoding(false));
        }

        public static void RunUninstall(string installDir, bool keepProgress)
        {
            StopProcessesFromDir(installDir);

            TryDeleteFile(GetDesktopShortcutPath());
            TryDeleteDir(GetStartMenuDir());
            TryDeleteFile(GetStartupVbsPath());

            string backupState = null;
            string statePath = Path.Combine(installDir, @"data\user_state.json");
            if (keepProgress && File.Exists(statePath))
            {
                backupState = Path.Combine(Path.GetTempPath(), "pph_user_state_backup_" + DateTime.Now.ToString("yyyyMMdd_HHmmss") + ".json");
                File.Copy(statePath, backupState, true);
            }

            // Clean folder asynchronously after this process exits (in case running from Desinstalar_PetitPlanetHub.exe)
            string cmdArgs = "/c ping 127.0.0.1 -n 3 >nul & rmdir /s /q \"" + installDir + "\"";
            if (!string.IsNullOrEmpty(backupState) && File.Exists(backupState))
            {
                string targetData = Path.Combine(installDir, "data");
                cmdArgs += " & mkdir \"" + targetData + "\" & move /y \"" + backupState + "\" \"" + statePath + "\"";
            }

            ProcessStartInfo psi = new ProcessStartInfo("cmd.exe", cmdArgs);
            psi.CreateNoWindow = true;
            psi.UseShellExecute = false;
            psi.WindowStyle = ProcessWindowStyle.Hidden;
            Process.Start(psi);
        }

        public static void LaunchHub(string installDir)
        {
            string venvPythonW = Path.Combine(installDir, @".venv\Scripts\pythonw.exe");
            string venvPython = Path.Combine(installDir, @".venv\Scripts\python.exe");
            string exe = File.Exists(venvPythonW) ? venvPythonW : venvPython;
            string appPy = Path.Combine(installDir, "app.py");
            if (!File.Exists(exe) || !File.Exists(appPy))
            {
                return;
            }
            ProcessStartInfo psi = new ProcessStartInfo(exe, "\"" + appPy + "\"");
            psi.WorkingDirectory = installDir;
            psi.UseShellExecute = false;
            psi.CreateNoWindow = true;
            Process.Start(psi);
        }

        private void StartWatcher(string vbsPath, string workDir)
        {
            try
            {
                ProcessStartInfo psi = new ProcessStartInfo("wscript.exe", "\"" + vbsPath + "\"");
                psi.WorkingDirectory = workDir;
                psi.UseShellExecute = false;
                psi.CreateNoWindow = true;
                Process.Start(psi);
            }
            catch (Exception ex)
            {
                Log("Aviso ao iniciar watcher: " + ex.Message);
            }
        }

        private static void StopProcessesFromDir(string installDir)
        {
            try
            {
                string escaped = installDir.Replace("'", "''");
                string ps =
                    "$d = '" + escaped + "'; " +
                    "Get-CimInstance Win32_Process -Filter \"Name='pythonw.exe' OR Name='python.exe'\" | " +
                    "Where-Object { $_.CommandLine -and $_.CommandLine.IndexOf($d, [System.StringComparison]::OrdinalIgnoreCase) -ge 0 } | " +
                    "ForEach-Object { Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue }";
                ProcessStartInfo psi = new ProcessStartInfo("powershell.exe", "-NoProfile -ExecutionPolicy Bypass -Command \"" + ps.Replace("\"", "\\\"") + "\"");
                psi.CreateNoWindow = true;
                psi.UseShellExecute = false;
                using (Process p = Process.Start(psi))
                {
                    if (p != null) p.WaitForExit(8000);
                }
                Thread.Sleep(400);
            }
            catch
            {
            }
        }

        private void DownloadFile(string url, string destPath)
        {
            HttpWebRequest req = (HttpWebRequest)WebRequest.Create(url);
            req.UserAgent = "PetitPlanetHub-Installer/1.0.0";
            req.AllowAutoRedirect = true;
            req.Timeout = 60000;
            req.ReadWriteTimeout = 60000;

            using (HttpWebResponse resp = (HttpWebResponse)req.GetResponse())
            using (Stream src = resp.GetResponseStream())
            using (FileStream dst = File.Create(destPath))
            {
                byte[] buf = new byte[65536];
                int n;
                while ((n = src.Read(buf, 0, buf.Length)) > 0)
                {
                    dst.Write(buf, 0, n);
                }
            }
            Log("Download concluido: " + url + " (" + new FileInfo(destPath).Length + " bytes)");
        }

        private void CopyTreePreservingUserData(string sourceRoot, string targetRoot)
        {
            string[] skipFiles = new string[]
            {
                "data\\user_state.json",
                "data\\wiki_image_index.json",
                "data\\meowdb_image_index.json",
                "data\\.watcher.lock"
            };

            string[] files = Directory.GetFiles(sourceRoot, "*", SearchOption.AllDirectories);
            foreach (string src in files)
            {
                string rel = src.Substring(sourceRoot.Length).TrimStart('\\', '/');
                string relWin = rel.Replace('/', '\\');

                if (relWin.StartsWith(".git\\", StringComparison.OrdinalIgnoreCase) ||
                    relWin.StartsWith("dist\\", StringComparison.OrdinalIgnoreCase) ||
                    relWin.StartsWith("tests\\", StringComparison.OrdinalIgnoreCase) ||
                    relWin.StartsWith("data\\img_cache\\", StringComparison.OrdinalIgnoreCase) ||
                    relWin.StartsWith(".venv\\", StringComparison.OrdinalIgnoreCase) ||
                    relWin.EndsWith(".lnk", StringComparison.OrdinalIgnoreCase))
                {
                    continue;
                }

                string dst = Path.Combine(targetRoot, relWin);
                bool protectedFile = false;
                foreach (string sf in skipFiles)
                {
                    if (string.Equals(relWin, sf, StringComparison.OrdinalIgnoreCase))
                    {
                        protectedFile = true;
                        break;
                    }
                }
                if (protectedFile && File.Exists(dst))
                {
                    continue;
                }

                string dstDir = Path.GetDirectoryName(dst);
                if (!string.IsNullOrEmpty(dstDir))
                {
                    Directory.CreateDirectory(dstDir);
                }
                File.Copy(src, dst, true);
            }
        }

        private string FindPythonExe()
        {
            List<string> candidates = new List<string>();
            string localApp = Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData);
            string[] vers = new string[] { "313", "312", "314", "311", "310" };

            foreach (string v in vers)
            {
                candidates.Add(Path.Combine(localApp, @"Programs\Python\Python" + v + @"\python.exe"));
            }
            string pf = Environment.GetFolderPath(Environment.SpecialFolder.ProgramFiles);
            foreach (string v in vers)
            {
                candidates.Add(Path.Combine(pf, @"Python" + v + @"\python.exe"));
            }

            foreach (string c in candidates)
            {
                if (IsValidPython(c)) return c;
            }

            string fromWhere = RunCapture("where.exe", "python.exe");
            if (!string.IsNullOrEmpty(fromWhere))
            {
                foreach (string raw in fromWhere.Split(new char[] { '\r', '\n' }, StringSplitOptions.RemoveEmptyEntries))
                {
                    string p = raw.Trim();
                    if (p.IndexOf("WindowsApps", StringComparison.OrdinalIgnoreCase) >= 0) continue;
                    if (IsValidPython(p)) return p;
                }
            }

            string pyLauncher = RunCapture("py.exe", "-3 -c \"import sys; print(sys.executable)\"");
            if (!string.IsNullOrEmpty(pyLauncher))
            {
                string first = pyLauncher.Split(new char[] { '\r', '\n' }, StringSplitOptions.RemoveEmptyEntries)[0].Trim();
                if (IsValidPython(first)) return first;
            }

            return null;
        }

        private bool IsValidPython(string exePath)
        {
            if (string.IsNullOrEmpty(exePath) || !File.Exists(exePath)) return false;
            if (exePath.IndexOf("WindowsApps", StringComparison.OrdinalIgnoreCase) >= 0) return false;
            string outStr = RunCapture(exePath, "-c \"import sys; print('OK' if sys.version_info >= (3,10) else 'OLD')\"");
            return outStr != null && outStr.Trim() == "OK";
        }

        private int RunProcess(string exe, string args, string workDir)
        {
            Log("RUN: " + exe + " " + args);
            ProcessStartInfo psi = new ProcessStartInfo(exe, args);
            psi.WorkingDirectory = workDir;
            psi.UseShellExecute = false;
            psi.CreateNoWindow = true;
            psi.RedirectStandardOutput = true;
            psi.RedirectStandardError = true;

            StringBuilder sbOut = new StringBuilder();
            StringBuilder sbErr = new StringBuilder();
            using (Process p = new Process())
            {
                p.StartInfo = psi;
                p.OutputDataReceived += delegate(object s, DataReceivedEventArgs e)
                {
                    if (!string.IsNullOrEmpty(e.Data)) sbOut.AppendLine(e.Data);
                };
                p.ErrorDataReceived += delegate(object s, DataReceivedEventArgs e)
                {
                    if (!string.IsNullOrEmpty(e.Data)) sbErr.AppendLine(e.Data);
                };
                p.Start();
                p.BeginOutputReadLine();
                p.BeginErrorReadLine();
                p.WaitForExit();
                if (sbOut.Length > 0) Log("STDOUT: " + sbOut.ToString().Trim());
                if (sbErr.Length > 0) Log("STDERR: " + sbErr.ToString().Trim());
                return p.ExitCode;
            }
        }

        private string RunCapture(string exe, string args)
        {
            try
            {
                ProcessStartInfo psi = new ProcessStartInfo(exe, args);
                psi.UseShellExecute = false;
                psi.CreateNoWindow = true;
                psi.RedirectStandardOutput = true;
                psi.RedirectStandardError = true;
                using (Process p = Process.Start(psi))
                {
                    if (p == null) return null;
                    string output = p.StandardOutput.ReadToEnd();
                    p.WaitForExit(10000);
                    return p.ExitCode == 0 ? output : null;
                }
            }
            catch
            {
                return null;
            }
        }

        private static void CreateShortcut(string lnkPath, string targetPath, string arguments, string workDir, string iconPath, string description)
        {
            Type shellType = Type.GetTypeFromProgID("WScript.Shell");
            if (shellType == null) return;
            object shell = Activator.CreateInstance(shellType);
            object sc = shellType.InvokeMember("CreateShortcut", BindingFlags.InvokeMethod, null, shell, new object[] { lnkPath });
            Type scType = sc.GetType();
            scType.InvokeMember("TargetPath", BindingFlags.SetProperty, null, sc, new object[] { targetPath });
            scType.InvokeMember("Arguments", BindingFlags.SetProperty, null, sc, new object[] { arguments });
            scType.InvokeMember("WorkingDirectory", BindingFlags.SetProperty, null, sc, new object[] { workDir });
            if (File.Exists(iconPath))
            {
                scType.InvokeMember("IconLocation", BindingFlags.SetProperty, null, sc, new object[] { iconPath });
            }
            scType.InvokeMember("Description", BindingFlags.SetProperty, null, sc, new object[] { description });
            scType.InvokeMember("Save", BindingFlags.InvokeMethod, null, sc, null);
        }

        private static void TryDeleteFile(string path)
        {
            try { if (File.Exists(path)) File.Delete(path); } catch { }
        }

        private static void TryDeleteDir(string path)
        {
            try { if (Directory.Exists(path)) Directory.Delete(path, true); } catch { }
        }
    }

    sealed class InstallerForm : Form
    {
        private readonly string _installDir;
        private readonly bool _alreadyInstalled;
        private readonly bool _startInUninstall;

        private CheckBox _chkShortcuts;
        private CheckBox _chkAutoStart;
        private ProgressBar _progress;
        private Label _lblStatus;
        private Button _btnPrimary;
        private Button _btnUninstall;
        private bool _completed;

        public InstallerForm(bool startInUninstall)
        {
            _installDir = InstallerEngine.GetDefaultInstallDir();
            _alreadyInstalled = InstallerEngine.IsInstalled(_installDir);
            _startInUninstall = startInUninstall;

            Text = Program.AppTitle + Program.T(" — Instalador", " — Installer");
            ClientSize = new Size(460, 355);
            FormBorderStyle = FormBorderStyle.FixedDialog;
            MaximizeBox = false;
            StartPosition = FormStartPosition.CenterScreen;
            BackColor = Color.FromArgb(246, 243, 236); // #F6F3EC Cozy Creme
            ForeColor = Color.FromArgb(43, 38, 33);    // #2B2621
            Font = new Font("Segoe UI", 9.5f);

            Icon appIcon = null;
            try
            {
                appIcon = Icon.ExtractAssociatedIcon(Application.ExecutablePath);
                if (appIcon != null) Icon = appIcon;
            }
            catch { }

            // Header panel
            Panel header = new Panel();
            header.Location = new Point(0, 0);
            header.Size = new Size(460, 92);
            header.BackColor = Color.White;
            Controls.Add(header);

            Panel line = new Panel();
            line.Location = new Point(0, 92);
            line.Size = new Size(460, 1);
            line.BackColor = Color.FromArgb(229, 223, 211); // #E5DFD3
            Controls.Add(line);

            PictureBox pic = new PictureBox();
            pic.Location = new Point(22, 18);
            pic.Size = new Size(56, 56);
            pic.SizeMode = PictureBoxSizeMode.Zoom;
            if (appIcon != null)
            {
                pic.Image = appIcon.ToBitmap();
            }
            header.Controls.Add(pic);

            Label lblTitle = new Label();
            lblTitle.Text = Program.AppTitle;
            lblTitle.Font = new Font("Segoe UI", 14f, FontStyle.Bold);
            lblTitle.ForeColor = Color.FromArgb(43, 38, 33);
            lblTitle.Location = new Point(92, 20);
            lblTitle.Size = new Size(345, 28);
            header.Controls.Add(lblTitle);

            Label lblSub = new Label();
            lblSub.Text = Program.T(
                "Guia rápido, Omnifólio, Receitas e Auto-detecção de Vizinhos",
                "Quick guide, Omnidex, Recipes & Auto Neighbor Detection");
            lblSub.Font = new Font("Segoe UI", 9f);
            lblSub.ForeColor = Color.FromArgb(100, 93, 84);
            lblSub.Location = new Point(94, 50);
            lblSub.Size = new Size(345, 24);
            header.Controls.Add(lblSub);

            // Options
            _chkShortcuts = new CheckBox();
            _chkShortcuts.Text = Program.T(
                "Criar atalho na Área de Trabalho e Menu Iniciar",
                "Create Desktop and Start Menu shortcuts");
            _chkShortcuts.Checked = true;
            _chkShortcuts.Location = new Point(24, 118);
            _chkShortcuts.Size = new Size(412, 26);
            Controls.Add(_chkShortcuts);

            _chkAutoStart = new CheckBox();
            _chkAutoStart.Text = Program.T(
                "Abrir automaticamente quando o Petit Planet iniciar",
                "Start automatically when Petit Planet launches");
            _chkAutoStart.Checked = true;
            _chkAutoStart.Location = new Point(24, 148);
            _chkAutoStart.Size = new Size(412, 26);
            Controls.Add(_chkAutoStart);

            // Progress
            _progress = new ProgressBar();
            _progress.Location = new Point(24, 198);
            _progress.Size = new Size(412, 22);
            _progress.Minimum = 0;
            _progress.Maximum = 100;
            _progress.Value = 0;
            Controls.Add(_progress);

            _lblStatus = new Label();
            _lblStatus.Text = _alreadyInstalled
                ? Program.T("Já instalado neste PC. Clique em Atualizar para baixar a última versão.", "Already installed. Click Update to get the latest version.")
                : Program.T("Pronto para instalar. Leva menos de 1 minuto.", "Ready to install. Takes less than 1 minute.");
            _lblStatus.ForeColor = Color.FromArgb(75, 67, 59);
            _lblStatus.Location = new Point(24, 228);
            _lblStatus.Size = new Size(412, 34);
            Controls.Add(_lblStatus);

            // Primary button
            _btnPrimary = new Button();
            _btnPrimary.Text = _alreadyInstalled
                ? Program.T("Atualizar / Reinstalar", "Update / Reinstall")
                : Program.T("Instalar agora", "Install now");
            _btnPrimary.BackColor = Color.FromArgb(46, 114, 70); // #2E7246 Sage
            _btnPrimary.ForeColor = Color.White;
            _btnPrimary.FlatStyle = FlatStyle.Flat;
            _btnPrimary.FlatAppearance.BorderSize = 0;
            _btnPrimary.Font = new Font("Segoe UI", 9.5f, FontStyle.Bold);
            _btnPrimary.Location = new Point(246, 278);
            _btnPrimary.Size = new Size(190, 38);
            _btnPrimary.Cursor = Cursors.Hand;
            _btnPrimary.Click += OnPrimaryClick;
            Controls.Add(_btnPrimary);

            // Uninstall button
            _btnUninstall = new Button();
            _btnUninstall.Text = Program.T("Desinstalar", "Uninstall");
            _btnUninstall.BackColor = Color.White;
            _btnUninstall.ForeColor = Color.FromArgb(168, 64, 40); // #A84028 Terra
            _btnUninstall.FlatStyle = FlatStyle.Flat;
            _btnUninstall.FlatAppearance.BorderColor = Color.FromArgb(236, 198, 188);
            _btnUninstall.Location = new Point(24, 278);
            _btnUninstall.Size = new Size(124, 38);
            _btnUninstall.Cursor = Cursors.Hand;
            _btnUninstall.Visible = _alreadyInstalled || _startInUninstall;
            _btnUninstall.Click += OnUninstallClick;
            Controls.Add(_btnUninstall);

            // Footer
            Label lblFoot = new Label();
            lblFoot.Text = Program.T(
                "Instala em %LOCALAPPDATA%\\PetitPlanetHub (sem precisar de admin).",
                "Installs to %LOCALAPPDATA%\\PetitPlanetHub (no admin needed).");
            lblFoot.Font = new Font("Segoe UI", 8.2f);
            lblFoot.ForeColor = Color.FromArgb(120, 112, 102);
            lblFoot.Location = new Point(24, 326);
            lblFoot.Size = new Size(412, 20);
            Controls.Add(lblFoot);

            Shown += delegate
            {
                if (_startInUninstall)
                {
                    OnUninstallClick(this, EventArgs.Empty);
                }
            };
        }

        private void OnPrimaryClick(object sender, EventArgs e)
        {
            if (_completed)
            {
                InstallerEngine.LaunchHub(_installDir);
                Close();
                return;
            }

            _btnPrimary.Enabled = false;
            _btnUninstall.Enabled = false;
            _chkShortcuts.Enabled = false;
            _chkAutoStart.Enabled = false;

            bool shortcuts = _chkShortcuts.Checked;
            bool autoStart = _chkAutoStart.Checked;

            Thread worker = new Thread(delegate()
            {
                InstallerEngine engine = new InstallerEngine(_installDir, shortcuts, autoStart, false);
                engine.OnProgress += delegate(int pct, string msg)
                {
                    if (IsDisposed) return;
                    BeginInvoke(new MethodInvoker(delegate
                    {
                        _progress.Value = Math.Max(0, Math.Min(100, pct));
                        _lblStatus.Text = msg;
                    }));
                };

                try
                {
                    engine.RunInstall();
                    if (IsDisposed) return;
                    BeginInvoke(new MethodInvoker(delegate
                    {
                        _completed = true;
                        _btnPrimary.Text = Program.T("Abrir Petit Planet Hub", "Open Petit Planet Hub");
                        _btnPrimary.Enabled = true;
                        _btnUninstall.Visible = true;
                        _btnUninstall.Enabled = true;
                    }));
                }
                catch (Exception ex)
                {
                    engine.Log("ERROR: " + ex.ToString());
                    if (IsDisposed) return;
                    BeginInvoke(new MethodInvoker(delegate
                    {
                        _lblStatus.Text = Program.T("Erro: ", "Error: ") + ex.Message;
                        _btnPrimary.Enabled = true;
                        _btnUninstall.Enabled = true;
                        _chkShortcuts.Enabled = true;
                        _chkAutoStart.Enabled = true;
                        MessageBox.Show(
                            Program.T("Nao foi possivel concluir a instalacao:\n\n", "Installation could not be completed:\n\n") + ex.Message +
                            Program.T("\n\nDetalhes em: ", "\n\nDetails in: ") + Path.Combine(_installDir, "install.log"),
                            Program.AppTitle,
                            MessageBoxButtons.OK,
                            MessageBoxIcon.Error);
                    }));
                }
            });
            worker.IsBackground = true;
            worker.Start();
        }

        private void OnUninstallClick(object sender, EventArgs e)
        {
            DialogResult confirm = MessageBox.Show(
                Program.T("Deseja desinstalar o Petit Planet Hub deste computador?", "Uninstall Petit Planet Hub from this computer?"),
                Program.AppTitle,
                MessageBoxButtons.YesNo,
                MessageBoxIcon.Question);
            if (confirm != DialogResult.Yes)
            {
                if (_startInUninstall) Close();
                return;
            }

            DialogResult keep = MessageBox.Show(
                Program.T("Deseja manter seu progresso salvo (Omnifólio, diárias e configurações)?", "Keep your saved progress (Omnidex, dailies and settings)?"),
                Program.AppTitle,
                MessageBoxButtons.YesNo,
                MessageBoxIcon.Information);

            InstallerEngine.RunUninstall(_installDir, keep == DialogResult.Yes);
            MessageBox.Show(
                keep == DialogResult.Yes
                    ? Program.T("Petit Planet Hub removido! Seu progresso foi mantido em %LOCALAPPDATA%\\PetitPlanetHub\\data.", "Petit Planet Hub removed! Your progress was kept in %LOCALAPPDATA%\\PetitPlanetHub\\data.")
                    : Program.T("Petit Planet Hub removido completamente.", "Petit Planet Hub completely removed."),
                Program.AppTitle,
                MessageBoxButtons.OK,
                MessageBoxIcon.Information);
            Close();
        }
    }
}
