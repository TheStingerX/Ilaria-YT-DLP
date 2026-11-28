using System;
using System.Diagnostics;
using System.IO;
using System.Threading;
using System.Windows.Forms;

internal static class Launcher
{
    [STAThread]
    private static void Main()
    {
        bool first;
        using (var instance = new Mutex(true, @"Local\IlariaYTDLP", out first))
        {
            if (!first)
            {
                MessageBox.Show("Ilaria YT-DLP is already running.", "Ilaria YT-DLP",
                    MessageBoxButtons.OK, MessageBoxIcon.Information);
                return;
            }

            string root = AppDomain.CurrentDomain.BaseDirectory;
            string appDir = Path.Combine(root, "App");
            string runtimePythonw = Path.Combine(appDir, @"runtime\pythonw.exe");
            string venvPythonw = Path.Combine(appDir, @".venv\Scripts\pythonw.exe");
            string pythonw = File.Exists(runtimePythonw) ? runtimePythonw : venvPythonw;
            string script = Path.Combine(appDir, "studio.py");

            if (!File.Exists(pythonw))
            {
                MessageBox.Show(
                    "Python runtime missing (checked App\\runtime and App\\.venv).\nRun App\\Setup.cmd before starting Ilaria YT-DLP.",
                    "Ilaria YT-DLP — Missing Environment",
                    MessageBoxButtons.OK,
                    MessageBoxIcon.Warning);
                return;
            }

            var start = new ProcessStartInfo(pythonw, "\"" + script + "\"");
            start.WorkingDirectory = appDir;
            start.UseShellExecute = false;
            start.CreateNoWindow = true;

            try
            {
                using (var child = Process.Start(start))
                {
                    child.WaitForExit();
                    if (child.ExitCode != 0)
                    {
                        MessageBox.Show(
                            "Ilaria YT-DLP exited with an error (code " + child.ExitCode + ").\nCheck App\\logs\\studio.log for details.",
                            "Ilaria YT-DLP — Startup Error",
                            MessageBoxButtons.OK,
                            MessageBoxIcon.Error);
                    }
                }
            }
            catch (Exception error)
            {
                MessageBox.Show(
                    "Unable to start the Python runtime for Ilaria YT-DLP.\n" + error.Message,
                    "Ilaria YT-DLP — Startup Error",
                    MessageBoxButtons.OK,
                    MessageBoxIcon.Error);
            }
        }
    }
}
