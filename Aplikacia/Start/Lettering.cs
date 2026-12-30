using System;
using System.IO;
using System.Diagnostics;
using System.Windows.Forms;
using System.Runtime.InteropServices;
using System.Reflection;
[assembly: AssemblyTitle("Ručný lettering")]
[assembly: AssemblyProduct("Ručný lettering")]
class Lettering {
    [STAThread]
    static int Main(string[] args) {
        try {
            string root = Path.GetFullPath(Path.Combine(AppDomain.CurrentDomain.BaseDirectory, @"..\.."));
            string python = Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData), @"Programs\Python\Python312\pythonw.exe");
            string app = Path.Combine(root, "app.py");
            if (!File.Exists(app)) throw new FileNotFoundException("Chýba app.py",app);
            if (!File.Exists(python)) python = "pythonw.exe";
            bool check = args.Length==1 && args[0]=="--check";
            var start = new ProcessStartInfo(python, "-B \""+app+"\"" + (check?" list":""));
            start.WorkingDirectory = root;
            start.UseShellExecute = false;
            start.CreateNoWindow = true;
            if(check) {
                start.FileName=python.Substring(0,python.Length-5)+".exe";
                using (var proc = Process.Start(start)){proc.WaitForExit();return proc.ExitCode;}
            }
            Process.Start(start);
            return 0;
        } catch(Exception e) {
            if(args.Length==0) MessageBox.Show(e.Message,"Ručný lettering",MessageBoxButtons.OK,MessageBoxIcon.Error);
            return 1;
        }
    }
}
