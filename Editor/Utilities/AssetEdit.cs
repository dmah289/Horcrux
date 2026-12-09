using System;
using System.Text;
using UnityEditor;

namespace Horcrux.Editor.Utilities
{
    /// <summary>
    /// Sửa hàng loạt asset bằng code (eval, chuyển dữ liệu khi dời field) qua <see cref="SerializedObject"/>, lưu đúng asset vừa
    /// đổi. Không gọi <c>AssetDatabase.SaveAssets</c>: lệnh đó ghi luôn mọi asset developer đang sửa dở.
    /// </summary>
    public static class AssetEdit
    {
        /// <summary>
        /// Gọi <paramref name="edit"/> cho mỗi asset chính khớp <paramref name="filter"/> (cú pháp <c>FindAssets</c>, vd
        /// <c>"t:MyConfig"</c>) trong <paramref name="folders"/> (null là cả project). Edit đặt giá trị qua SerializedObject và
        /// trả ghi chú cho log. Có property đổi thì apply rồi lưu asset đó; không đổi thì log "không đổi", nên edit chỉ gán giá
        /// trị đích thì chạy lại vô hại. Một asset khớp đang có thay đổi chưa lưu thì ném trước khi sửa asset nào, vì lưu sẽ ghi
        /// luôn phần của developer. Edit ném giữa chừng thì asset đã lưu trước đó giữ nguyên. Trả log, mỗi asset một dòng.
        /// </summary>
        public static string EditAll(string filter, string[] folders, Func<SerializedObject, string> edit)
        {
            var guids = AssetDatabase.FindAssets(filter, folders);
            var assets = new UnityEngine.Object[guids.Length];
            for (int i = 0; i < guids.Length; i++)
            {
                var path = AssetDatabase.GUIDToAssetPath(guids[i]);
                assets[i] = AssetDatabase.LoadMainAssetAtPath(path);
                if (EditorUtility.IsDirty(assets[i]))
                    throw new InvalidOperationException(path + " có thay đổi chưa lưu: lưu hay bỏ trước");
            }

            var log = new StringBuilder();
            foreach (var asset in assets)
            {
                using var so = new SerializedObject(asset);
                var note = edit(so);
                var path = AssetDatabase.GetAssetPath(asset);
                if (!so.ApplyModifiedPropertiesWithoutUndo())
                {
                    log.AppendLine(path + ": không đổi" + (string.IsNullOrEmpty(note) ? "" : " — " + note));
                    continue;
                }

                EditorUtility.SetDirty(asset);
                AssetDatabase.SaveAssetIfDirty(asset);
                log.AppendLine(path + ": " + (string.IsNullOrEmpty(note) ? "đã lưu" : note));
            }

            return guids.Length == 0 ? "không asset nào khớp " + filter : log.ToString();
        }
    }
}
