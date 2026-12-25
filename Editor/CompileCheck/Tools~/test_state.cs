// run_editmode.py chạy bằng `script eval_file`. Trả "<số lượt test đang chạy> <số test đã xong của các lượt đó>".
// Test Framework giữ các lượt trong TestJobDataHolder (internal), không có API công khai nào cho biết tiến độ. Bản khác
// dời hay đổi tên thì eval ném, nơi gọi coi là "không biết" chứ không coi là "không có lượt nào".
var all = System.Reflection.BindingFlags.Public | System.Reflection.BindingFlags.NonPublic | System.Reflection.BindingFlags.Instance
    | System.Reflection.BindingFlags.Static | System.Reflection.BindingFlags.FlattenHierarchy;
var holder = System.Type.GetType("UnityEditor.TestTools.TestRunner.TestRun.TestJobDataHolder, UnityEditor.TestRunner", true);
int runs = 0, done = 0;
foreach (var job in (System.Collections.IEnumerable)holder.GetField("TestRuns", all).GetValue(holder.GetProperty("instance", all).GetValue(null)))
{
    if (!(bool)job.GetType().GetField("isRunning", all).GetValue(job)) continue;
    runs++;
    var progress = job.GetType().GetField("testProgress", all).GetValue(job);
    if (progress != null) done += ((System.Collections.ICollection)progress.GetType().GetField("CompletedTests", all).GetValue(progress)).Count;
}
return runs + " " + done;
