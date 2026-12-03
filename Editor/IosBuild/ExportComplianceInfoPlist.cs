// UnityEditor.iOS.Xcode chỉ có khi cài iOS Build Support; máy chỉ build Android vẫn compile được nhờ guard này.
#if UNITY_IOS
using System.IO;
using UnityEditor;
using UnityEditor.Build;
using UnityEditor.Build.Reporting;
using UnityEditor.iOS.Xcode;

namespace Horcrux.Editor.IosBuild
{
    /// <summary>
    /// Ghi <c>ITSAppUsesNonExemptEncryption = false</c> vào Info.plist sau mỗi lần build iOS để App Store Connect không
    /// hỏi export compliance ở mỗi bản upload. Chỉ đúng khi game không tự mã hoá ngoài HTTPS của hệ thống.
    /// </summary>
    internal sealed class ExportComplianceInfoPlist : IPostprocessBuildWithReport
    {
        const string NonExemptEncryptionKey = "ITSAppUsesNonExemptEncryption";

        public int callbackOrder => 0;

        public void OnPostprocessBuild(BuildReport report)
        {
            if (report.summary.platform != BuildTarget.iOS) return;

            var plistPath = Path.Combine(report.summary.outputPath, "Info.plist");
            var plist = new PlistDocument();
            plist.ReadFromFile(plistPath);
            plist.root.SetBoolean(NonExemptEncryptionKey, false);
            plist.WriteToFile(plistPath);
        }
    }
}
#endif
