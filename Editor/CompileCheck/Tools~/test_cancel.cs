// run_editmode.py chạy bằng `script eval_file`. Huỷ mọi lượt test đang chạy trong Editor, trả số lượt nhận lệnh huỷ.
// Lệnh `test cancel` và hạn giờ của `test run` chỉ bỏ nơi nhận kết quả, lượt trong Editor vẫn chạy tiếp; CancelTestRun mới
// dừng lượt, sau vài frame.
var all = System.Reflection.BindingFlags.Public | System.Reflection.BindingFlags.NonPublic | System.Reflection.BindingFlags.Instance
    | System.Reflection.BindingFlags.Static | System.Reflection.BindingFlags.FlattenHierarchy;
var holder = System.Type.GetType("UnityEditor.TestTools.TestRunner.TestRun.TestJobDataHolder, UnityEditor.TestRunner", true);
int cancelled = 0;
foreach (var job in new System.Collections.ArrayList((System.Collections.ICollection)holder.GetField("TestRuns", all).GetValue(holder.GetProperty("instance", all).GetValue(null))))
{
    if (!(bool)job.GetType().GetField("isRunning", all).GetValue(job)) continue;
    if (UnityEditor.TestTools.TestRunner.Api.TestRunnerApi.CancelTestRun((string)job.GetType().GetField("guid", all).GetValue(job))) cancelled++;
}
return cancelled;
