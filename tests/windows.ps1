# A dedicated WinForms receiver for verifying foreground selection and SendKeys.
$ErrorActionPreference = 'Stop'
Add-Type -OutputAssembly "$PWD/SpotBye.exe" -OutputType WindowsApplication -ReferencedAssemblies System.Windows.Forms,System.Drawing -TypeDefinition @'
using System;
using System.IO;
using System.Windows.Forms;
public static class Receiver {
    [STAThread] public static void Main() {
        var f = new Form { Text = "Bridge input test", KeyPreview = true };
        var t = new TextBox { Text = "replace this", Dock = DockStyle.Top };
        f.Controls.Add(t);
        bool ready = false;
        f.KeyDown += (sender, e) => {
            if (e.Control && e.KeyCode == Keys.L) { t.Focus(); ready = true; e.SuppressKeyPress = true; }
            if (ready && e.KeyCode == Keys.Enter) {
                File.AppendAllText(Environment.GetEnvironmentVariable("SFN_RESULTS"), t.Text + Environment.NewLine);
                ready = false;
                e.SuppressKeyPress = true;
            }
        };
        Application.Run(f);
    }
}
'@
